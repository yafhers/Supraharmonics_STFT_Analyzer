// axi_stream_mux_3to1_reg_sync.v
// MUX 3→1 registrado, sincroniza 'sel' a clk y evita glitches.

module axi_stream_mux_3to1_ (
  input  wire        clk,
  input  wire        aresetn,

  input  wire [31:0] s0_tdata,
  input  wire        s0_tvalid,

  input  wire [31:0] s1_tdata,
  input  wire        s1_tvalid,

  input  wire [31:0] s2_tdata,
  input  wire        s2_tvalid,
  
  input  wire [31:0] s3_tdata,
  input  wire        s3_tvalid,
  
  input  wire [31:0] s4_tdata,
  input  wire        s4_tvalid,

  
  input  wire [31:0] s5_tdata,
  input  wire        s5_tvalid,
  
  input  wire [31:0] s6_tdata,
  input  wire        s6_tvalid,
  
  input  wire [31:0] s7_tdata,
  input  wire        s7_tvalid,

  input  wire [2:0]  sel_in,     // puede venir de otra domain o lógica lenta
  output reg  [31:0] m_tdata,
  output reg         m_tvalid
);

  // Sincronización de 'sel' a clk (doble flop)
  reg [2:0] sel_sync1, sel_sync2;
  always @(posedge clk or negedge aresetn) begin
    if (!aresetn) begin
      sel_sync1 <= 3'b000;
      sel_sync2 <= 3'b000;
    end else begin
      sel_sync1 <= sel_in;
      sel_sync2 <= sel_sync1;
    end
  end

  // Selección combinacional
  reg [31:0] next_tdata;
  reg        next_tvalid;
  always @* begin
    case (sel_sync2)
      3'b000: begin next_tdata = s0_tdata; next_tvalid = s0_tvalid; end
      3'b001: begin next_tdata = s1_tdata; next_tvalid = s1_tvalid; end
      3'b010: begin next_tdata = s2_tdata; next_tvalid = s2_tvalid; end
      3'b011: begin next_tdata = s3_tdata; next_tvalid = s3_tvalid; end
      3'b100: begin next_tdata = s4_tdata; next_tvalid = s4_tvalid; end
      3'b101: begin next_tdata = s5_tdata; next_tvalid = s5_tvalid; end
      3'b110: begin next_tdata = s6_tdata; next_tvalid = s6_tvalid; end
      3'b111: begin next_tdata = s7_tdata; next_tvalid = s7_tvalid; end
      default: begin next_tdata = 32'd0;  next_tvalid = 1'b0;      end
    endcase
  end

  // Registro de salida
  always @(posedge clk or negedge aresetn) begin
    if (!aresetn) begin
      m_tdata  <= 32'd0;
      m_tvalid <= 1'b0;
    end else begin
      m_tdata  <= next_tdata;
      m_tvalid <= next_tvalid;
    end
  end

endmodule
