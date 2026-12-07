module axis_cropper #(  
    parameter DATA_WIDTH = 32  
)(  
    input  wire                  clk,  
    input  wire                  aresetn,  

    // AXIS Slave (desde la FFT)  
    input  wire [DATA_WIDTH-1:0] s_axis_tdata,  
    input  wire                  s_axis_tvalid,  
    input  wire                  s_axis_tlast,  
    output wire                  s_axis_tready,  

    // AXIS Master (a bloque marker)  
    output reg  [DATA_WIDTH-1:0] m_axis_tdata,  
    output reg                   m_axis_tvalid,  
    output reg                   m_axis_tlast,  
    input  wire                  m_axis_tready,  

    // Cuántos datos recortar del paquete FFT (16 bits)  
    input  wire [15:0]           crop_len  
);  

    // Estados  
    localparam S_WAIT = 2'd0;  
    localparam S_PASS = 2'd1;  
    localparam S_DROP = 2'd2;  

    reg [1:0] state;  
    reg [15:0] crop_cnt;  

    assign s_axis_tready = m_axis_tready;  
    //(state == S_PASS && m_axis_tready)      // Handshake normal  
     //|| (state == S_DROP)                       // Si estamos "ignorando", SIEMPRE listos (para tragar lo que sea)  
     //|| (state == S_WAIT && s_axis_tvalid);     // Primer dato del paquete entra

    always @(posedge clk) begin  
        if (!aresetn) begin  
            state        <= S_WAIT;  
            crop_cnt     <= 0;  
            m_axis_tdata  <= 0;  
            m_axis_tvalid <= 0;  
            m_axis_tlast  <= 0;  
        end else begin  
            // Defaults  
            m_axis_tdata  <= 0;  
            m_axis_tvalid <= 0;  
            m_axis_tlast  <= 0;  
            case (state)  
                S_WAIT: begin  
                    if (s_axis_tvalid) begin  
                        crop_cnt <= 1;  
                        // Permite pasar primera palabra  
                        m_axis_tdata  <= s_axis_tdata;  
                        m_axis_tvalid <= 1;  
                        // Si solo crop_len=1, poner TLAST inmediatamente  
                        m_axis_tlast  <= (crop_len == 16'd1) ? 1'b1 : 1'b0;  
                        state         <= (crop_len == 16'd1) ? S_DROP : S_PASS;  
                    end  
                end  

                S_PASS: begin  
                    // Solo avanzar si entra dato y downstream listo  
                    if (s_axis_tvalid && m_axis_tready) begin  
                        m_axis_tdata  <= s_axis_tdata;  
                        m_axis_tvalid <= 1;  
                        crop_cnt      <= crop_cnt + 1;  
                        if (crop_cnt == crop_len-1) begin  
                            m_axis_tlast <= 1;  
                            state        <= S_DROP; // Luego ignorar hasta TLAST de entrada  
                        end  
                    end  
                end  

                S_DROP: begin  
                    // Todo dato entrante se ignora hasta TLAST  
                    if (s_axis_tvalid && s_axis_tlast) begin  
                        state <= S_WAIT;  
                    end  
                end  
            endcase  
        end  
    end  

endmodule  
