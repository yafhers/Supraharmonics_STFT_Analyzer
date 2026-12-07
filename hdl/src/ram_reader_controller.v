

`timescale 1ns / 1ps

module ram_reader_controller #(
    parameter DATA_WIDTH = 16,
    parameter ADDR_WIDTH = 17,       // 131072 direcciones
    parameter BUFFER_SIZE = 131072,
    parameter LATENCY     = 2        // Latencia del IP Block Memory
)(
    // --- Entradas del Sistema ---
    input  wire clk,
    input  wire aresetn,
    input  wire enable,              // Pulso para iniciar la lectura completa
    
    // --- Interfaz con el IP Block Memory (Puerto B) ---
    output wire [ADDR_WIDTH-1:0] ram_addr,
    output wire ram_en,              // Habilita el puerto de lectura
    input  wire [DATA_WIDTH-1:0] ram_dout, // Dato que llega desde la RAM
    
    // --- Salidas hacia el siguiente bloque de procesamiento ---
    output wire [DATA_WIDTH-1:0] data_out,
    output wire t_valid_out,         // Indica que data_out es válido
    output wire t_last_out,          // NUEVO: Indica el último dato del paquete
    output reg  busy                 // 1 = Leyendo, 0 = Standby
);

    // Definición de Estados
    localparam STATE_IDLE = 1'b0;
    localparam STATE_READ = 1'b1;

    reg state;
    reg [ADDR_WIDTH-1:0] addr_counter;
    reg enable_prev;

    // --- Pipeline de Validez (Shift Register) ---
    reg [LATENCY-1:0] valid_pipeline;

    // --- Pipeline de Último Dato (Shift Register) ---
    // NUEVO: Retrasa la señal de "fin de conteo" para que coincida con el dato
    reg [LATENCY-1:0] last_pipeline;

    // --- Detección de Flanco de Subida ---
    wire enable_rising_edge;
    assign enable_rising_edge = (enable && !enable_prev);

    // --- Lógica Combinacional de Salida ---
    assign ram_addr = addr_counter;
    assign ram_en   = (state == STATE_READ);
    assign data_out = ram_dout;
    
    // Salidas sincronizadas con la latencia
    assign t_valid_out = valid_pipeline[LATENCY-1];
    assign t_last_out  = last_pipeline[LATENCY-1]; // NUEVO: Salida del pipeline

    // --- Proceso Secuencial ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            state          <= STATE_IDLE;
            addr_counter   <= {ADDR_WIDTH{1'b0}};
            busy           <= 1'b0;
            enable_prev    <= 1'b0;
            valid_pipeline <= {LATENCY{1'b0}};
            last_pipeline  <= {LATENCY{1'b0}}; // NUEVO: Reset del pipeline
        end else begin
            // Detector de flanco
            enable_prev <= enable;

            // --- Pipeline de Control ---
            // 1. Valid Pipeline: Entra '1' si estamos leyendo
            valid_pipeline <= {valid_pipeline[LATENCY-2:0], (state == STATE_READ)};
            
            // 2. Last Pipeline (NUEVO): Entra '1' SOLO si estamos leyendo la ULTIMA dirección
            // Detectamos el momento exacto en que pedimos la dirección 131071
            if ((state == STATE_READ) && (addr_counter == BUFFER_SIZE - 1)) begin
                last_pipeline <= {last_pipeline[LATENCY-2:0], 1'b1};
            end else begin
                last_pipeline <= {last_pipeline[LATENCY-2:0], 1'b0};
            end

            // --- Máquina de Estados ---
            case (state)
                STATE_IDLE: begin
                    busy <= 1'b0;
                    addr_counter <= {ADDR_WIDTH{1'b0}};
                    
                    if (enable_rising_edge) begin
                        state <= STATE_READ;
                        busy  <= 1'b1;
                    end
                end

                STATE_READ: begin
                    busy <= 1'b1;
                    
                    if (addr_counter == BUFFER_SIZE - 1) begin
                        state <= STATE_IDLE;
                        // El addr_counter se reseteará al volver a IDLE en el siguiente ciclo
                    end else begin
                        addr_counter <= addr_counter + 1;
                    end
                end
            endcase
        end
    end

endmodule