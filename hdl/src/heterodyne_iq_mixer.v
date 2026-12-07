

module heterodyne_iq_mixer #(
    parameter DATA_WIDTH = 16,
    parameter FRAC_BITS  = 15,
    parameter INITIAL_PHASE_INC = 1208053,
    parameter PHASE_STEP = 13422,
    parameter TOTAL_FRAMES = 1024
)(
    // --- Control General ---
    input  wire clk,
    input  wire aresetn,
    input  wire enable,
    
    // --- Interfaz con RAM Reader ---
    input  wire signed [DATA_WIDTH-1:0] data_in,
    input  wire tvalid_in,
    input  wire tlast_in,
    output reg  syn_reader,
    
    // --- Interfaz con DDS Compiler (AHORA DOBLE) ---
    // El DDS debe configurarse para output SIN y COS
    input  wire signed [DATA_WIDTH-1:0] data_dds_cos, 
    input  wire signed [DATA_WIDTH-1:0] data_dds_sin, 
    input  wire tvalid_dds,
    output reg  [31:0] phase_increment,
    
    // --- Salidas (Magnitud calculada) ---
    output reg  signed [DATA_WIDTH-1:0] data_out, // Ahora es Magnitud (siempre positiva)
    output reg  tvalid_out,
    output reg  tlast_out,
    output reg  busy
);

    // Definición de Estados
    localparam STATE_IDLE        = 3'd0;
    localparam STATE_SETUP_FREQ  = 3'd1;
    localparam STATE_TRIGGER_RAM = 3'd2;
    localparam STATE_PROCESS     = 3'd3;
    localparam STATE_NEXT_STEP   = 3'd4;

    reg [2:0] state;
    reg [10:0] loop_counter;
    reg enable_prev;
    wire enable_rising = (enable && !enable_prev);

    // --- Datapath I/Q ---
    reg signed [2*DATA_WIDTH-1:0] prod_i;
    reg signed [2*DATA_WIDTH-1:0] prod_q;
    
    reg signed [DATA_WIDTH-1:0] i_shifted;
    reg signed [DATA_WIDTH-1:0] q_shifted;

    // --- Pipeline de Control ---
    reg [2:0] valid_pipe; // Aumentamos pipeline por el cálculo de magnitud
    reg [2:0] last_pipe;

    // --- Variables para Cálculo de Magnitud ---
    reg signed [DATA_WIDTH-1:0] abs_i;
    reg signed [DATA_WIDTH-1:0] abs_q;
    reg signed [DATA_WIDTH-1:0] max_val;
    reg signed [DATA_WIDTH-1:0] min_val;
    reg signed [DATA_WIDTH-1:0] magnitude_approx;

    // --- 1. Máquina de Estados (Control de Barrido) - IGUAL QUE ANTES ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            state           <= STATE_IDLE;
            syn_reader      <= 1'b0;
            phase_increment <= INITIAL_PHASE_INC;
            loop_counter    <= 11'd0;
            busy            <= 1'b0;
            enable_prev     <= 1'b0;
        end else begin
            enable_prev <= enable;

            case (state)
                STATE_IDLE: begin
                    busy <= 1'b0;
                    syn_reader <= 1'b0;
                    loop_counter <= 11'd0;
                    if (enable_rising) begin
                        state <= STATE_SETUP_FREQ;
                        phase_increment <= INITIAL_PHASE_INC;
                        busy <= 1'b1;
                    end
                end
                STATE_SETUP_FREQ: begin
                    busy <= 1'b1;
                    state <= STATE_TRIGGER_RAM;
                end
                STATE_TRIGGER_RAM: begin
                    syn_reader <= 1'b1; 
                    state <= STATE_PROCESS;
                end
                STATE_PROCESS: begin
                    syn_reader <= 1'b0;
                    if (tlast_in && tvalid_in) begin
                        state <= STATE_NEXT_STEP;
                    end
                end
                STATE_NEXT_STEP: begin
                    if (loop_counter == TOTAL_FRAMES - 1) begin
                        state <= STATE_IDLE;
                    end else begin
                        loop_counter <= loop_counter + 1;
                        phase_increment <= phase_increment + PHASE_STEP;
                        state <= STATE_SETUP_FREQ;
                    end
                end
                default: state <= STATE_IDLE;
            endcase
        end
    end

    // --- 2. Datapath: Mezcla I/Q y Cálculo de Magnitud ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            prod_i <= 0; prod_q <= 0;
            i_shifted <= 0; q_shifted <= 0;
            abs_i <= 0; abs_q <= 0;
            max_val <= 0; min_val <= 0;
            data_out <= 0;
            valid_pipe <= 0; last_pipe <= 0;
        end else begin
            
            // --- ETAPA 1: Multiplicación (I & Q) ---
            if (tvalid_in) begin
                prod_i <= data_in * data_dds_cos;
                prod_q <= data_in * data_dds_sin;
            end
            // Pipeline de control (entra al stage 1)
            valid_pipe[0] <= (tvalid_in && tvalid_dds);
            last_pipe[0]  <= tlast_in;

            // --- ETAPA 2: Scaling y Valor Absoluto ---
            // Recuperamos formato Q1.15
            i_shifted = prod_i >>> FRAC_BITS;
            q_shifted = prod_q >>> FRAC_BITS;
            
            // Valor Absoluto
            abs_i <= (i_shifted < 0) ? -i_shifted : i_shifted;
            abs_q <= (q_shifted < 0) ? -q_shifted : q_shifted;
            
            valid_pipe[1] <= valid_pipe[0];
            last_pipe[1]  <= last_pipe[0];

            // --- ETAPA 3: Aproximación de Magnitud ---
            // Algoritmo: Mag ≈ Max + (3/8)*Min
            // Es una aproximación eficiente a sqrt(I^2+Q^2)
            if (abs_i > abs_q) begin
                max_val <= abs_i;
                min_val <= abs_q;
            end else begin
                max_val <= abs_q;
                min_val <= abs_i;
            end
            
            // Cálculo: Max + 0.25*Min + 0.125*Min (equivale a Max + 0.375*Min)
            magnitude_approx <= max_val + (min_val >>> 2) + (min_val >>> 3);

            // Salida final
            data_out    <= magnitude_approx;
            tvalid_out  <= valid_pipe[1]; // Latencia total = 3 ciclos desde mult (ajustado aquí)
            tlast_out   <= last_pipe[1];
        end
    end

endmodule
