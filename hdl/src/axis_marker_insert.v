module axis_marker_insert #(  
    parameter DATA_WIDTH    = 32,  
    parameter KEEP_WIDTH    = 4,  
    parameter MARKER_PREFIX = 16'hEEEE, // Los 16 bits superiores para identificar que es el marker
    parameter MARKER_LEN    = 1         // ¿Cuántas palabras extra quieres al final? (ej. 1)
)(  
    input  wire                  clk,  
    input  wire                  aresetn,  

    // AXI Stream Slave (from Crop/CORDIC logic)  
    input  wire [DATA_WIDTH-1:0] s_axis_tdata,  
    input  wire [15:0]           s_axis_tuser,  // NUEVO: Exponente del bloque (2 canales x 8 bits)
    input  wire                  s_axis_tvalid,  
    input  wire                  s_axis_tlast,  
    output wire                  s_axis_tready,  

    // AXI Stream Master (to AXI DMA)  
    output reg  [DATA_WIDTH-1:0] m_axis_tdata,  
    output reg                   m_axis_tvalid,  
    output reg  [KEEP_WIDTH-1:0] m_axis_tkeep,  
    output reg                   m_axis_tlast,  
    input  wire                  m_axis_tready,  

    // How many TLASTs to count per output packet  
    input  wire [7:0]            blk_per_packet  
);  

    // States  
    localparam S_NORMAL    = 2'd0;  
    localparam S_MARKER    = 2'd1;  
    localparam S_LAST_MARK = 2'd2; // Insert marker + TLAST  
    
    reg [3:0]  marker_cnt;  
    reg [7:0]  block_cnt;    // counts tlasts  
    reg [1:0]  state;  
    
    // Registro para capturar el exponente del frame actual
    reg [15:0] captured_tuser; 

    assign s_axis_tready = (state == S_NORMAL) ? m_axis_tready : 1'b0;  

    always @(posedge clk) begin  
        if(!aresetn) begin  
            m_axis_tdata   <= {DATA_WIDTH{1'b0}};  
            m_axis_tvalid  <= 0;  
            m_axis_tkeep   <= {KEEP_WIDTH{1'b1}};  
            m_axis_tlast   <= 0;  
            marker_cnt     <= 0;  
            block_cnt      <= 0;  
            state          <= S_NORMAL;  
            captured_tuser <= 16'd0;
        end else begin 
            m_axis_tlast <= 0;   
            case(state)  
                S_NORMAL: begin  
                    if (s_axis_tvalid && m_axis_tready) begin  
                        m_axis_tdata  <= s_axis_tdata;  
                        m_axis_tvalid <= 1;  
                        m_axis_tkeep  <= {KEEP_WIDTH{1'b1}};  
                        m_axis_tlast  <= 0;  
                        
                        // Capturamos el TUSER. Como es constante durante todo el frame, 
                        // se actualizará validamente con cada dato del frame actual.
                        captured_tuser <= s_axis_tuser;

                        if (s_axis_tlast) begin  
                            marker_cnt <= 0;  
                            // Check if reached N-1 blocks yet  
                            if (block_cnt == blk_per_packet-1) begin  
                                block_cnt <= 0; // Will go to LAST_MARK  
                                state <= S_LAST_MARK;  
                            end else begin  
                                block_cnt <= block_cnt + 1;  
                                state <= S_MARKER;  
                            end  
                        end  
                    end else begin  
                        m_axis_tvalid <= 0;  
                    end  
                end  

                S_MARKER: begin  // Regular marker, no TLAST at output  
                    if (m_axis_tready) begin  
                        // Insertamos el prefijo seguido del exponente capturado
                        m_axis_tdata  <= {MARKER_PREFIX, captured_tuser};  
                        m_axis_tvalid <= 1;  
                        m_axis_tkeep  <= {KEEP_WIDTH{1'b1}};  
                        m_axis_tlast  <= 0;  
                        marker_cnt    <= marker_cnt + 1;  
                        if (marker_cnt == MARKER_LEN-1) begin  
                            state <= S_NORMAL;  
                        end  
                    end else begin  
                        m_axis_tvalid <= 0;  
                    end  
                end  

                S_LAST_MARK: begin // Marker with TLAST in the LAST word only!  
                    if (m_axis_tready) begin  
                        // Insertamos el prefijo seguido del exponente capturado
                        m_axis_tdata  <= {MARKER_PREFIX, captured_tuser};  
                        m_axis_tvalid <= 1;  
                        m_axis_tkeep  <= {KEEP_WIDTH{1'b1}};  
                        // TLAST solo en el último marker  
                        if (marker_cnt == MARKER_LEN-1) begin  
                            m_axis_tlast <= 1;  
                            state <= S_NORMAL;  
                            marker_cnt <= 0;  
                        end else begin  
                            m_axis_tlast <= 0;  
                            marker_cnt <= marker_cnt + 1;  
                        end  
                    end else begin  
                        m_axis_tvalid <= 0;  
                    end  
                end  
            endcase  
        end  
    end  

endmodule
