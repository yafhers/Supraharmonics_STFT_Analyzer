
// -----------------------------------------------------------------------------
// axis_window_2ch
// Aplica ventana (misma para ambos canales) a un stream AXIS de 2x16b en tdata.
// Usa ROM BMG (latencia lectura total = 2 ciclos). Propaga TLAST por frame.
// Coeficientes de Ventana: Q15 Con Signo (-32768 a +32767)
// -----------------------------------------------------------------------------
module axis_window_2ch #(
  parameter integer N       = 8192,   // longitud de la ventana
  parameter integer DATA_W  = 16,     // ancho por canal (signed)
  parameter integer COEF_W  = 16      // ancho coef (Q15 signed)
)(
  input  wire                 aclk,
  input  wire                 aresetn,

  // S_AXIS (desde FIFO de paquetes)
  input  wire [31:0]          s_tdata,   // {ch2[31:16], ch1[15:0]}
  input  wire                 s_tvalid,
  output wire                 s_tready,
  input  wire                 s_tlast,

  // M_AXIS (hacia FFT)
  output reg  [31:0]          m_tdata,
  output reg                  m_tvalid,
  input  wire                 m_tready,
  output reg                  m_tlast,

  // ROM BMG (ventana)
  output wire [12:0]          addra,     // addr de 13 bits para N=8192
  input  wire [COEF_W-1:0]    douta,     // coef Q15 (signed)
  output wire                 ena
);

  localparam integer FRAC = 15;
  
  // ------------------------------
  // Handshake y control de índice
  // ------------------------------
  wire advance    = s_tvalid && m_tready; // avanzamos si hay dato y salida lista
  assign s_tready = m_tready;             // backpressure directo
  assign ena      = advance;              // lee la ROM al avanzar

  // Índice 0..N-1 y reset por TLAST
  reg [12:0] idx;
  always @(posedge aclk) begin
    if (!aresetn) begin
      idx <= 0;
    end else if (advance) begin
      if (s_tlast || idx == N-1) idx <= 0;
      else                       idx <= idx + 1'b1;
    end
  end
  assign addra = idx;

  // ----------------------------------------
  // Pipeline para alinear latencia de la ROM (2 ciclos)
  // ----------------------------------------
  wire signed [DATA_W-1:0] ch1_in = s_tdata[15:0];
  wire signed [DATA_W-1:0] ch2_in = s_tdata[31:16];

  reg signed [DATA_W-1:0] ch1_d1, ch2_d1, ch1_d2, ch2_d2;
  reg vld_d1, vld_d2;
  reg lst_d1, lst_d2;

  always @(posedge aclk) begin
    if (!aresetn) begin
      ch1_d1 <= 0; ch2_d1 <= 0;
      ch1_d2 <= 0; ch2_d2 <= 0;
      vld_d1 <= 0; vld_d2 <= 0;
      lst_d1 <= 0; lst_d2 <= 0;
    end else if (advance) begin
      // Pasa el dato normalmente
      ch1_d1 <= ch1_in; ch2_d1 <= ch2_in;
      vld_d1 <= s_tvalid; lst_d1 <= s_tlast;
      
      ch1_d2 <= ch1_d1; ch2_d2 <= ch2_d1;
      vld_d2 <= vld_d1; lst_d2 <= lst_d1;
    end else if (m_tready) begin
      // Si el stream de entrada se pausa (s_tvalid=0) pero la salida
      // está lista, debemos vaciar (flush) las burbujas del pipeline.
      vld_d1 <= 1'b0;
      vld_d2 <= vld_d1;
      ch1_d2 <= ch1_d1; ch2_d2 <= ch2_d1;
      lst_d2 <= lst_d1;
    end
  end

  // ----------------------------------------
  // Multiplicación Q15 con Signo
  // ----------------------------------------
  // Le decimos a Vivado que la salida de la ROM tiene signo
  wire signed [COEF_W-1:0] coef_signed = $signed(douta); 

  // Multiplicador: 16b * 16b = 32b
  localparam integer PROD_W = DATA_W + COEF_W; 
  wire signed [PROD_W-1:0] prod1_mul = ch1_d2 * coef_signed;
  wire signed [PROD_W-1:0] prod2_mul = ch2_d2 * coef_signed;

  // Redondeo simétrico: sumar 2^14 antes del shift
  wire signed [PROD_W-1:0] ROUND_BIAS = 1 << (FRAC - 1); 
  wire signed [PROD_W-1:0] prod1_rnd = prod1_mul + ROUND_BIAS;
  wire signed [PROD_W-1:0] prod2_rnd = prod2_mul + ROUND_BIAS;

  // Desplazamiento Q15. Tomamos 17 bits temporalmente para evitar que
  // el caso (-32768 * -32768 = +32768) se desborde antes de saturar.
  wire signed [DATA_W:0] y1_full = prod1_rnd >>> FRAC; 
  wire signed [DATA_W:0] y2_full = prod2_rnd >>> FRAC;

  // ----------------------------------------
  // Saturación a 16 bits con signo
  // ----------------------------------------
  function [DATA_W-1:0] sat16;
    input signed [DATA_W:0] x;
    begin
      if (x > 17'sd32767)       sat16 = 16'sd32767;
      else if (x < -17'sd32768) sat16 = -16'sd32768;
      else                      sat16 = x[15:0];
    end
  endfunction

  // Empaquetar salida final
  wire [31:0] tdata_out = {sat16(y2_full), sat16(y1_full)};

  // --------------------------
  // Salida AXIS Registrada
  // --------------------------
  always @(posedge aclk) begin
    if (!aresetn) begin
      m_tvalid <= 1'b0;
      m_tlast  <= 1'b0;
      m_tdata  <= 32'd0;
    end else if (m_tready) begin
      m_tvalid <= vld_d2;
      m_tlast  <= lst_d2;
      m_tdata  <= tdata_out;
    end
  end

endmodule