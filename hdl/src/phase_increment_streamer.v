module phase_increment_streamer (
    input  wire         clk,
    input  wire         resetn,       // active low asynchronous reset
    input  wire [31:0]  gpio_data,    // phase increment desde GPIO
    output wire [31:0]  tdata,        // AXIS tdata
    output wire         tvalid,       // AXIS tvalid
    input  wire         tready        // AXIS tready
);
    // El bloque siempre mantiene tvalid alto (siempre hay dato listo)
    assign tdata  = gpio_data;
    assign tvalid = 1'b1;
    // No requiere control adicional si solo quieres pasar la data.

    // Si prefieres que tvalid solo se active cuando tready está alto y capturar el dato sólo al handshake:
    // reg [15:0] phase_reg;
    // always @(posedge clk or negedge resetn) begin
    //     if (!resetn)
    //         phase_reg <= 16'd0;
    //     else if (tready)
    //         phase_reg <= gpio_data;
    // end
    // assign tdata = phase_reg;
    // assign tvalid = 1'b1; // AXI-Stream siempre listo (siempre disponible un dato)
endmodule
