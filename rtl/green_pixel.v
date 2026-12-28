// Combinational leaf-colour filter. One unsigned RGB888 pixel at a time.
// Output exg fits in signed 10 bits (-510..510). No frame memory.
module green_pixel (
    input wire [7:0] red, green, blue,
    output wire signed [9:0] exg,
    output wire mask
);
    wire signed [9:0] twice_green = {1'b0,green,1'b0};
    wire signed [9:0] others = {2'b0,red} + {2'b0,blue};
    assign exg = twice_green - others;
    assign mask = (green >= 8'd48) && (exg >= 10'sd35);
endmodule
