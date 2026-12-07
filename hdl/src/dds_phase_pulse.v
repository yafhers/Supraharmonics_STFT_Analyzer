
module dds_phase_pulse_continuous (
    input  wire        aclk,
    input  wire        aresetn,
    
    // Interfaz AXI-Stream de Entrada (Fase del DDS) - Ahora de 32 bits
    input  wire [31:0] s_axi_tdata,
    input  wire        s_axi_tvalid,
    
    // Entrada GPIO: Ancho del pulso en ciclos de reloj (100 MHz = 10 ns por ciclo)
    input  wire [15:0] gpio_pulse_width,
    
    // Interfaz AXI-Stream de Salida (Pulso hacia el exterior) - Mantenida en 16 bits
    output reg  [15:0] m_axi_tdata,
    output reg         m_axi_tvalid
);

    // Registros internos adaptados a 32 bits para la fase
    reg [31:0] prev_phase;
    reg [15:0] pulse_counter;
    reg        pulse_active;

    // Detector de cruce (+PI a -PI) adaptado a 32 bits. 
    // +PI (0x7FFFFFFF) a -PI (0x80000000) -> MSB (bit 31) pasa de 0 a 1.
    wire cross_detect = (prev_phase[31] == 1'b0) && (s_axi_tdata[31] == 1'b1);

    always @(posedge aclk) begin
        if (!aresetn) begin
            prev_phase    <= 32'd0;
            pulse_counter <= 16'd0;
            pulse_active  <= 1'b0;
            m_axi_tdata   <= 16'd0;
            m_axi_tvalid  <= 1'b0;
        end else begin
            // El pipeline avanza cuando hay un dato válido
            if (s_axi_tvalid) begin
                prev_phase   <= s_axi_tdata;
                m_axi_tvalid <= 1'b1; // Reflejamos que la salida es válida

                if (cross_detect) begin
                    // --- INICIO DEL PULSO ---
                    if (gpio_pulse_width > 0) begin
                        pulse_counter <= gpio_pulse_width - 1'b1; 
                        m_axi_tdata   <= 16'd32000;               
                        pulse_active  <= 1'b1;
                    end else begin
                        m_axi_tdata   <= 16'd0;
                        pulse_active  <= 1'b0;
                    end
                    
                end else if (pulse_active) begin
                    // --- DURANTE EL PULSO ---
                    if (pulse_counter > 0) begin
                        pulse_counter <= pulse_counter - 1'b1; 
                        m_axi_tdata   <= 16'd32000;            
                    end else begin
                        pulse_active  <= 1'b0;
                        m_axi_tdata   <= 16'd0;                
                    end
                    
                end else begin
                    // --- REPOSO ---
                    m_axi_tdata <= 16'd0;
                end
            end else begin
                // Si la entrada no es válida, no propagamos
                m_axi_tvalid <= 1'b0;
            end
        end
    end

endmodule
