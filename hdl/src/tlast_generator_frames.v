
module tlast_generator_frames (  
    input  wire        clk,  
    input  wire        aresetn,             // Señal de reinicio activo en bajo  

    // Entrada desde el ADC (o bloque anterior)  
    input  wire [31:0] s_axis_tdata,        // Entrada de datos
    input  wire        s_axis_tvalid,       // Señal TValid del ADC
    input  wire        s_axis_tlast,        // NUEVO: Necesario para detectar fin del frame entrante
    output wire        s_axis_tready,       // Señal TReady hacia el ADC  

    // Entrada desde ZYNQ 
    input  wire [15:0] buffer_size,         // Cantidad de frames a juntar para formar el gran frame

    // Salida hacia el AXI DMA  
    output wire [31:0] m_axis_tdata,        // Salida de datos TData  
    output wire        m_axis_tvalid,       // Señal TValid hacia el AXI DMA  
    output wire        m_axis_tlast,        // Señal TLast hacia el AXI DMA  
    output wire [3:0]  m_axis_tkeep,        // Señal TKeep hacia el AXI DMA  
    input  wire        m_axis_tready        // Señal TReady desde el AXI DMA  
);  

    // Estados de la máquina
    localparam STATE_SYNC    = 1'b0; // Esperando el final de un frame para sincronizar
    localparam STATE_CAPTURE = 1'b1; // Capturando y agrupando frames

    // Registros internos  
    reg        state;
    reg [15:0] frame_count;  

    // -------------------------------------------------------------------------
    // Lógica de ruteo AXI-Stream (Combinacional para cero latencia)
    // -------------------------------------------------------------------------
    
    // En modo SYNC, aceptamos datos (para descartarlos) y vaciar el frame incompleto.
    // En modo CAPTURE, el avance depende estrictamente de que el DMA esté listo.
    assign s_axis_tready = (state == STATE_SYNC) ? 1'b1 : m_axis_tready;

    // Solo validamos la salida cuando estamos en el estado de captura
    assign m_axis_tvalid = (state == STATE_CAPTURE) ? s_axis_tvalid : 1'b0;
    assign m_axis_tdata  = s_axis_tdata;  
    assign m_axis_tkeep  = 4'b1111;  

    // El TLAST hacia el DMA SOLO se dispara cuando es el último dato del ÚLTIMO frame
    assign m_axis_tlast  = (state == STATE_CAPTURE) && s_axis_tlast && (frame_count >= buffer_size - 1);

    // -------------------------------------------------------------------------
    // Máquina de estados y contador de frames
    // -------------------------------------------------------------------------
    always @(posedge clk or negedge aresetn) begin  
        if (!aresetn) begin  
            state       <= STATE_SYNC;
            frame_count <= 16'd0;  
        end else begin  
            if (state == STATE_SYNC) begin
                // Descartar datos entrantes hasta encontrar el primer TLAST
                if (s_axis_tvalid && s_axis_tready && s_axis_tlast) begin
                    state       <= STATE_CAPTURE;  // Sincronizado, el siguiente dato es inicio de frame
                    frame_count <= 16'd0;
                end
            end else begin
                // ESTADO: CAPTURING
                if (s_axis_tvalid && m_axis_tready) begin  
                    // Evaluamos solo si hay un dato transferido exitosamente
                    if (s_axis_tlast) begin
                        // Hemos llegado al final de un frame individual entrante
                        if (frame_count >= buffer_size - 1) begin
                            // Terminó el "Mega-Frame", reiniciamos la cuenta para el siguiente
                            frame_count <= 16'd0;
                        end else begin
                            frame_count <= frame_count + 1'b1;
                        end
                    end
                end
            end
        end  
    end  

endmodule