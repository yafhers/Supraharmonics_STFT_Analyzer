
module stft_window_controller #(
    parameter DATA_WIDTH = 32,
    parameter ADDR_WIDTH = 13,       // 2^13 = 8192 posiciones
    parameter WINDOW_SIZE = 8192     // Tamaño de la ventana FFT
)(
    // --- Entradas del Sistema y Control ---
    input  wire clk,
    input  wire aresetn,
    input  wire enable,
    input  wire [15:0] size_delay,   // Hop Size: Cada cuántas muestras iniciar nueva ventana
    
    // --- Interfaz ADC (Escritura) ---
    input  wire [DATA_WIDTH-1:0] adc_tdata,
    input  wire adc_tvalid,
    
    // --- Interfaz Block Memory (Escritura - Port A) ---
    output wire [ADDR_WIDTH-1:0] ram_wr_addr,
    output wire [DATA_WIDTH-1:0] ram_wr_data,
    output wire ram_wr_en,
    output wire ram_wr_we,           // Write Enable
    
    // --- Interfaz Block Memory (Lectura - Port B) ---
    output wire [ADDR_WIDTH-1:0] ram_rd_addr,
    output wire ram_rd_en,
    input  wire [DATA_WIDTH-1:0] ram_dout, // Dato que viene de la RAM
    
    // --- Salida hacia FFT (Stream) ---
    output wire [DATA_WIDTH-1:0] tdata_out,
    output wire tvalid_out,
    output wire tlast_out,
    
    // --- Status ---
    output reg  buffer_full_flag     // Indica que ya se llenó la memoria al menos una vez
);

    // --- 1. Lógica de Escritura (Circular) ---
    reg [ADDR_WIDTH-1:0] wr_ptr;
    reg [15:0] hop_counter;
    reg trigger_read;               // Señal para iniciar la lectura de un frame
    reg [ADDR_WIDTH-1:0] snapshot_start_ptr; // Guarda dónde empieza este frame

    // Conexiones directas de escritura
    assign ram_wr_addr = wr_ptr;
    assign ram_wr_data = adc_tdata;
    assign ram_wr_en   = enable; // El puerto siempre habilitado si el bloque lo está
    assign ram_wr_we   = adc_tvalid && enable;

    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            wr_ptr           <= 0;
            hop_counter      <= 0;
            trigger_read     <= 0;
            buffer_full_flag <= 0;
            snapshot_start_ptr <= 0;
        end else if (enable) begin
            trigger_read <= 0; // Pulso de un solo ciclo

            if (adc_tvalid) begin
                // Incrementar puntero circularmente
                wr_ptr <= wr_ptr + 1;
                
                // Detectar si el buffer se llenó por primera vez
                if (wr_ptr == WINDOW_SIZE - 1) begin
                    buffer_full_flag <= 1'b1;
                end

                // Control de HOP (Salto)
                // Si el contador llega al size_delay, disparamos una lectura
                if (hop_counter >= size_delay - 1) begin
                    hop_counter <= 0;
                    
                    // Solo disparamos si el buffer ya tiene datos suficientes
                    if (buffer_full_flag || (wr_ptr == WINDOW_SIZE - 1)) begin
                        trigger_read <= 1'b1;
                        
                        // FOTO (SNAPSHOT): ¿Desde dónde leemos?
                        // En un buffer circular de tamaño N igual al tamaño de ventana N,
                        // el dato más antiguo (el inicio de la ventana histórica)
                        // está exactamente en la posición actual del puntero de escritura 
                        // (porque está a punto de ser sobrescrito).
                        // Ejemplo: Si wr_ptr es 10, la posición 10 tiene el dato de hace 8192 ciclos.
                        snapshot_start_ptr <= wr_ptr + 1; 
                    end
                end else begin
                    hop_counter <= hop_counter + 1;
                end
            end
        end
    end

    // --- 2. Lógica de Lectura (Extracción de Frame) ---
    reg [1:0] rd_state;
    localparam ST_IDLE = 2'd0;
    localparam ST_READ = 2'd1;

    reg [ADDR_WIDTH-1:0] rd_count;   // Cuenta de 0 a 8191
    reg [ADDR_WIDTH-1:0] rd_base_addr; // Dirección base capturada

    // Pipeline para compensar latencia de RAM (Usualmente 2 ciclos en BRAM)
    localparam LATENCY = 2;
    reg [LATENCY-1:0] valid_pipe;
    reg [LATENCY-1:0] last_pipe;

    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            rd_state     <= ST_IDLE;
            rd_count     <= 0;
            rd_base_addr <= 0;
            valid_pipe   <= 0;
            last_pipe    <= 0;
        end else begin
            // Shift register para las señales de control de salida
            // Entra '1' si estamos leyendo activamente
            valid_pipe <= {valid_pipe[LATENCY-2:0], (rd_state == ST_READ)};
            
            // Entra '1' si es la ÚLTIMA dirección leída (8191)
            if (rd_state == ST_READ && rd_count == WINDOW_SIZE - 1)
                last_pipe <= {last_pipe[LATENCY-2:0], 1'b1};
            else
                last_pipe <= {last_pipe[LATENCY-2:0], 1'b0};

            case (rd_state)
                ST_IDLE: begin
                    rd_count <= 0;
                    if (trigger_read) begin
                        rd_state <= ST_READ;
                        // Capturamos el puntero calculado en la etapa de escritura
                        // Para asegurar estabilidad, usamos el snapshot
                        rd_base_addr <= snapshot_start_ptr; 
                    end
                end

                ST_READ: begin
                    // Leemos los 8192 datos consecutivamente
                    if (rd_count == WINDOW_SIZE - 1) begin
                        rd_state <= ST_IDLE;
                        rd_count <= 0;
                    end else begin
                        rd_count <= rd_count + 1;
                    end
                end
            endcase
        end
    end

    // --- 3. Asignación de Salidas de Lectura ---
    
    // Dirección de lectura: Base + Contador (aprovechando overflow de 13 bits)
    assign ram_rd_addr = rd_base_addr + rd_count;
    
    // Habilitar lectura siempre que estemos en estado READ
    assign ram_rd_en = (rd_state == ST_READ);

    // --- 4. Salidas al FFT ---
    assign tdata_out  = ram_dout;       // Dato directo de la memoria
    assign tvalid_out = valid_pipe[LATENCY-1]; // Valid retrasado
    assign tlast_out  = last_pipe[LATENCY-1];  // Last retrasado

endmodule