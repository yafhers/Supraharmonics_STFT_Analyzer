
module ram_writer_controller #(
    parameter DATA_WIDTH = 16,
    parameter ADDR_WIDTH = 17,       // 2^17 = 131072 direcciones
    parameter BUFFER_SIZE = 131072   // Cantidad exacta de datos a guardar
)(
    // --- Entradas del Sistema ---
    input  wire clk,
    input  wire aresetn,             // Reset activo en bajo
    input  wire enable,              // Pulso de inicio (Start Trigger)
    input  wire t_valid,             // Indica si el dato actual es válido
    input  wire [DATA_WIDTH-1:0] data_in, // Dato proveniente del bloque anterior
    
    // --- Salidas hacia el IP Block Memory Generator (Puerto A) ---
    output wire [ADDR_WIDTH-1:0] ram_addr,
    output wire [DATA_WIDTH-1:0] ram_data,
    output wire ram_we,              // Write Enable: 1 = Escribir, 0 = No
    output wire ram_en,              // Chip Enable: Siempre activo durante captura
    
    // --- Salida de Estado (Opcional, para debug) ---
    output reg  busy                 // 1 = Escribiendo, 0 = Standby
);

    // Definición de Estados
    localparam STATE_IDLE  = 1'b0;
    localparam STATE_WRITE = 1'b1;

    reg state;
    reg [ADDR_WIDTH-1:0] addr_counter;
    reg enable_prev;                 // Para detectar flanco de subida

    // --- Detección de Flanco de Subida (Rising Edge) ---
    wire enable_rising_edge;
    assign enable_rising_edge = (enable && !enable_prev);

    // --- Conexiones directas a la RAM ---
    // El dato pasa directo a la memoria
    assign ram_data = data_in;
    // La dirección es el valor actual del contador
    assign ram_addr = addr_counter;
    
    // Solo escribimos en la RAM si:
    // 1. Estamos en estado WRITE (ocupados)
    // 2. La entrada t_valid es 1 (hay dato real)
    assign ram_we   = (state == STATE_WRITE) && t_valid;
    
    // Habilitamos el puerto de la RAM si estamos escribiendo
    assign ram_en   = (state == STATE_WRITE);

    // --- Máquina de Estados y Lógica de Contadores ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            state        <= STATE_IDLE;
            addr_counter <= {ADDR_WIDTH{1'b0}};
            busy         <= 1'b0;
            enable_prev  <= 1'b0;
        end else begin
            // Actualizar registro de flanco
            enable_prev <= enable;

            case (state)
                STATE_IDLE: begin
                    busy <= 1'b0;
                    // Esperamos flanco de subida en 'enable'
                    if (enable_rising_edge) begin
                        state        <= STATE_WRITE;
                        addr_counter <= {ADDR_WIDTH{1'b0}}; // Resetear puntero
                        busy         <= 1'b1;
                    end
                end

                STATE_WRITE: begin
                    busy <= 1'b1;
                    // Ignoramos 'enable' aquí (ya estamos ocupados)
                    
                    // Solo avanzamos si el dato entrante es válido
                    if (t_valid) begin
                        if (addr_counter == BUFFER_SIZE - 1) begin
                            // Llegamos al final del buffer
                            state <= STATE_IDLE;
                            // El último dato se escribirá en este ciclo gracias a ram_we
                        end else begin
                            // Avanzamos a la siguiente dirección
                            addr_counter <= addr_counter + 1;
                        end
                    end
                end
            endcase
        end
    end

endmodule
