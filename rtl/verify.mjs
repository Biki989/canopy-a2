// Run in rtl/ after npm install @yowasp/yosys
import {runYosys} from '@yowasp/yosys';
import fs from 'node:fs';
const files={'green_pixel.v':fs.readFileSync('green_pixel.v','utf8'),
'verify.v':`
module verify(input [7:0] r,g,b,output mismatch);
 wire signed [9:0] e;
 wire m;
 green_pixel dut(r,g,b,e,m);
 // Independent wider reference in signed arithmetic.
 wire signed [15:0] rr={8'b0,r}, gg={8'b0,g}, bb={8'b0,b};
 wire signed [15:0] expected=gg+gg-rr-bb;
 wire ref_mask=(gg>=16'sd48) && (expected>=16'sd35);
 assign mismatch=(ref_mask!=m) || (expected!={{6{e[9]}},e});
endmodule
`};
await runYosys(['-p','read_verilog green_pixel.v verify.v; prep -top verify -flatten; sat -verify -prove mismatch 0 -show-inputs; design -reset; read_verilog green_pixel.v; synth -noabc -top green_pixel; check -assert; stat'],files);

