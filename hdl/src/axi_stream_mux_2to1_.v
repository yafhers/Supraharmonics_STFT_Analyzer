// axi_stream_mux_3to1_reg_sync.v
// MUX 3→1 registrado, sincroniza 'sel' a clk y evita glitches.

module axi_stream_mux_2to1_ (
  input  wire        clk,
  input  wire        aresetn,

  input  wire [31:0] s0_tdata,
  input  wire        s0_tvalid,

  input  wire [31:0] s1_tdata,
  input  wire        s1_tvalid,

  

  input  wire        sel_in,     // puede venir de otra domain o lógica lenta
  output reg  [31:0] m_tdata,
  output reg         m_tvalid
);

  // Sincronización de 'sel' a clk (doble flop)
  reg [0:0] sel_sync1, sel_sync2;
  always @(posedge clk or negedge aresetn) begin
    if (!aresetn) begin
      sel_sync1 <= 1'b0;
      sel_sync2 <= 1'b0;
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
      2'b0: begin next_tdata = s0_tdata; next_tvalid = s0_tvalid; end
      2'b1: begin next_tdata = s1_tdata; next_tvalid = s1_tvalid; end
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
