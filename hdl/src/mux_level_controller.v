// mux_level_controller.v
// FSM de 3 estados para controlar sel_out[1:0] según buffer_size.
// Transiciones solo cuando tvalid=1. Estado inicial: 01.

module mux_level_controller (
  input  wire        clk,
  input  wire        aresetn,          // reset activo en bajo, síncrono o asíncrono según tu preferencia
  input  wire [15:0] buffer_size,
  input  wire        tvalid,           // pulso de evaluación (1 ciclo)

  output reg  [1:0]  sel_out           // 00, 01, 10 según estado
);

  // Codificación de estados y salidas mapeadas 1:1
  localparam [1:0] ST_00 = 2'b00;
  localparam [1:0] ST_01 = 2'b01;
  localparam [1:0] ST_10 = 2'b10;
  

  // Umbrales
  localparam [15:0] TH_HI = 16'd4096;
  localparam [15:0] TH_LO = 16'd4010;

  // Estado actual = salida (registro único)
  reg [1:0] state;

  // Opcional: registrar buffer_size al pulso tvalid para evitar variaciones intra-ciclo
  reg [15:0] buffer_size_lat;

  always @(posedge clk or negedge aresetn) begin
    if (!aresetn) begin
      state            <= ST_01;    // inicia en Estado_01
      sel_out          <= ST_01;
      buffer_size_lat  <= 16'd0;
    end else begin
      // Por defecto, mantener salida y estado
      sel_out <= state;

      if (tvalid) begin
        // Capturar buffer_size solo cuando tvalid, para evaluar con valor coherente
        buffer_size_lat <= buffer_size;

        // Evaluar transiciones según el estado actual
        case (state)
          ST_01: begin
            if (buffer_size > TH_HI) begin
              state   <= ST_00;
              sel_out <= ST_00;
            end else if (buffer_size < TH_LO) begin
              state   <= ST_10;
              sel_out <= ST_10;
            end else begin
              // permanece en ST_01
              state   <= ST_01;
              sel_out <= ST_01;
            end
          end

          ST_00: begin
            if (buffer_size < TH_LO) begin
              state   <= ST_01;
              sel_out <= ST_01;
            end else begin
              state   <= ST_00;
              sel_out <= ST_00;
            end
          end

          ST_10: begin
            if (buffer_size > TH_HI) begin
              state   <= ST_01;
              sel_out <= ST_01;
            end else begin
              state   <= ST_10;
              sel_out <= ST_10;
            end
          end

          default: begin
            state   <= ST_01;
            sel_out <= ST_01;
          end
        endcase
      end
      // Si tvalid=0: no se evalúa nada, se mantiene 'state' y 'sel_out'
    end
  end

endmodule
