module blackparrot_cce_alu_slice (clk,
    rst_n,
    alu_op_i,
    opd_a_i,
    opd_b_i,
    res_o);
 input clk;
 input rst_n;
 input [3:0] alu_op_i;
 input [7:0] opd_a_i;
 input [7:0] opd_b_i;
 output [7:0] res_o;

 wire _000_;
 wire _001_;
 wire _002_;
 wire _003_;
 wire _004_;
 wire _005_;
 wire _006_;
 wire _007_;
 wire _008_;
 wire _009_;
 wire _010_;
 wire _011_;
 wire _012_;
 wire _013_;
 wire _014_;
 wire _015_;
 wire _016_;
 wire _017_;
 wire _018_;
 wire _019_;
 wire _020_;
 wire _021_;
 wire _022_;
 wire _023_;
 wire _024_;
 wire _025_;
 wire _026_;
 wire _027_;
 wire _028_;
 wire _029_;
 wire _030_;
 wire _031_;
 wire _032_;
 wire _033_;
 wire _034_;
 wire _035_;
 wire _036_;
 wire _037_;
 wire _038_;
 wire _039_;
 wire _040_;
 wire _041_;
 wire _042_;
 wire _043_;
 wire _044_;
 wire _045_;
 wire _046_;
 wire _047_;
 wire _048_;
 wire _049_;
 wire _050_;
 wire _051_;
 wire _052_;
 wire _053_;
 wire _054_;
 wire _055_;
 wire _056_;
 wire _057_;
 wire _058_;
 wire _059_;
 wire _060_;
 wire _061_;
 wire _062_;
 wire _063_;
 wire _064_;
 wire _067_;
 wire _068_;
 wire _071_;
 wire _072_;
 wire _076_;
 wire _077_;
 wire _078_;
 wire _079_;
 wire _080_;
 wire _081_;
 wire _082_;
 wire _083_;
 wire _085_;
 wire _087_;
 wire _088_;
 wire _090_;
 wire _091_;
 wire _093_;
 wire _094_;
 wire _096_;
 wire _097_;
 wire _098_;
 wire _099_;
 wire _100_;
 wire _101_;
 wire _102_;
 wire _104_;
 wire _105_;
 wire _106_;
 wire _107_;
 wire _108_;
 wire _109_;
 wire _110_;
 wire _111_;
 wire _112_;
 wire _113_;
 wire _114_;
 wire _115_;
 wire _116_;
 wire _117_;
 wire _118_;
 wire _119_;
 wire _120_;
 wire _121_;
 wire _122_;
 wire _123_;
 wire _125_;
 wire _126_;
 wire _127_;
 wire _128_;
 wire _129_;
 wire _130_;
 wire _131_;
 wire _132_;
 wire _133_;
 wire _134_;
 wire _135_;
 wire _136_;
 wire _137_;
 wire _138_;
 wire _139_;
 wire _140_;
 wire _141_;
 wire _142_;
 wire _143_;
 wire _144_;
 wire _145_;
 wire _146_;
 wire _147_;
 wire _148_;
 wire _149_;
 wire _150_;
 wire _151_;
 wire _152_;
 wire _153_;
 wire _154_;
 wire _155_;
 wire _156_;
 wire _157_;
 wire _158_;
 wire _159_;
 wire _160_;
 wire _161_;
 wire _162_;
 wire _164_;
 wire _165_;
 wire _166_;
 wire _167_;
 wire _168_;
 wire _169_;
 wire _170_;
 wire _171_;
 wire _172_;
 wire _173_;
 wire _174_;
 wire _175_;
 wire _176_;
 wire _177_;
 wire _178_;
 wire _179_;
 wire _180_;
 wire _181_;
 wire _182_;
 wire _183_;
 wire _184_;
 wire _185_;
 wire _186_;
 wire _187_;
 wire _188_;
 wire _189_;
 wire _190_;
 wire _191_;
 wire _192_;
 wire _193_;
 wire _194_;
 wire _195_;
 wire _196_;
 wire _197_;
 wire _198_;
 wire _199_;
 wire _200_;
 wire _201_;
 wire _202_;
 wire _203_;
 wire _204_;
 wire _205_;
 wire _206_;
 wire _207_;
 wire _208_;
 wire _209_;
 wire _210_;
 wire _211_;
 wire _212_;
 wire _213_;
 wire _214_;
 wire _215_;
 wire _216_;
 wire _217_;
 wire _218_;
 wire _219_;
 wire _220_;
 wire _221_;
 wire _222_;
 wire _223_;
 wire _224_;
 wire _225_;
 wire _226_;
 wire _227_;
 wire _228_;
 wire _229_;
 wire _230_;
 wire _231_;
 wire _232_;
 wire _233_;
 wire _234_;
 wire _235_;
 wire _236_;
 wire _237_;
 wire _238_;
 wire _239_;
 wire _240_;
 wire _241_;
 wire _243_;
 wire _244_;
 wire _245_;
 wire _246_;
 wire _247_;
 wire _248_;
 wire _249_;
 wire _250_;
 wire net1;
 wire net2;
 wire net3;
 wire net4;
 wire net5;
 wire net6;
 wire net7;
 wire net8;
 wire net9;
 wire net10;
 wire net11;
 wire net12;
 wire net13;
 wire net14;
 wire net15;
 wire net16;
 wire net17;
 wire net18;
 wire net19;
 wire net20;
 wire net21;
 wire net22;
 wire net23;
 wire net24;
 wire net25;
 wire net26;
 wire net27;
 wire net28;
 wire net93;
 wire net91;
 wire net92;
 wire net96;
 wire net95;
 wire net114;
 wire net98;
 wire net97;
 wire net109;
 wire net99;
 wire net100;
 wire net104;
 wire net103;
 wire net101;
 wire net102;
 wire net106;
 wire net105;
 wire net107;
 wire net108;
 wire net111;
 wire net110;
 wire net112;
 wire net113;
 wire net130;
 wire net123;
 wire net119;
 wire net122;
 wire net121;
 wire net120;
 wire net129;
 wire net131;
 wire net132;
 wire net126;
 wire net124;
 wire net127;
 wire net128;
 wire net125;
 wire net133;
 wire net137;
 wire net136;
 wire net134;
 wire net135;
 wire net138;
 wire net142;
 wire net139;
 wire net140;
 wire net141;
 wire net143;
 wire net87;
 wire net88;
 wire net89;
 wire net90;
 wire net94;
 wire net115;
 wire net116;
 wire net117;
 wire net118;

 sky130_fd_sc_hd__inv_2 _252_ (.A(net13),
    .Y(_008_));
 sky130_fd_sc_hd__inv_2 _253_ (.A(net15),
    .Y(_046_));
 sky130_fd_sc_hd__inv_2 _254_ (.A(net7),
    .Y(_045_));
 sky130_fd_sc_hd__inv_2 _255_ (.A(net18),
    .Y(_031_));
 sky130_fd_sc_hd__inv_2 _256_ (.A(net19),
    .Y(_026_));
 sky130_fd_sc_hd__inv_2 _257_ (.A(net17),
    .Y(_036_));
 sky130_fd_sc_hd__nor2_1 _260_ (.A(net13),
    .B(net124),
    .Y(_067_));
 sky130_fd_sc_hd__nor2_1 _261_ (.A(net15),
    .B(net16),
    .Y(_068_));
 sky130_fd_sc_hd__nor4b_1 _264_ (.A(net3),
    .B(net2),
    .C(net4),
    .D_N(net143),
    .Y(_071_));
 sky130_fd_sc_hd__a31oi_1 _265_ (.A1(_036_),
    .A2(_067_),
    .A3(_068_),
    .B1(net87),
    .Y(_072_));
 sky130_fd_sc_hd__xnor2_1 _266_ (.A(net18),
    .B(_072_),
    .Y(_022_));
 sky130_fd_sc_hd__inv_2 _267_ (.A(net20),
    .Y(_061_));
 sky130_fd_sc_hd__inv_2 _269_ (.A(net12),
    .Y(_060_));
 sky130_fd_sc_hd__nor3_1 _272_ (.A(net108),
    .B(net117),
    .C(net103),
    .Y(_076_));
 sky130_fd_sc_hd__nor2b_1 _273_ (.A(_003_),
    .B_N(_011_),
    .Y(_077_));
 sky130_fd_sc_hd__o21a_1 _274_ (.A1(_018_),
    .A2(_017_),
    .B1(_021_),
    .X(_078_));
 sky130_fd_sc_hd__o31ai_1 _275_ (.A1(_010_),
    .A2(_017_),
    .A3(_077_),
    .B1(_078_),
    .Y(_079_));
 sky130_fd_sc_hd__nand2b_1 _276_ (.A_N(_059_),
    .B(_024_),
    .Y(_080_));
 sky130_fd_sc_hd__nor2_1 _277_ (.A(_020_),
    .B(_023_),
    .Y(_081_));
 sky130_fd_sc_hd__nand3_1 _278_ (.A(_059_),
    .B(_079_),
    .C(_081_),
    .Y(_082_));
 sky130_fd_sc_hd__o21ai_0 _279_ (.A1(_079_),
    .A2(_080_),
    .B1(_082_),
    .Y(_083_));
 sky130_fd_sc_hd__nor4_2 _281_ (.A(net18),
    .B(net19),
    .C(net17),
    .D(net20),
    .Y(_085_));
 sky130_fd_sc_hd__mux2i_1 _283_ (.A0(net7),
    .A1(net5),
    .S(net124),
    .Y(_087_));
 sky130_fd_sc_hd__nand2_1 _284_ (.A(net126),
    .B(net99),
    .Y(_088_));
 sky130_fd_sc_hd__o22ai_1 _286_ (.A1(net125),
    .A2(_087_),
    .B1(_088_),
    .B2(net124),
    .Y(_090_));
 sky130_fd_sc_hd__nand3_1 _287_ (.A(net120),
    .B(_085_),
    .C(_090_),
    .Y(_091_));
 sky130_fd_sc_hd__mux4_2 _289_ (.A0(net11),
    .A1(net89),
    .A2(net139),
    .A3(net94),
    .S0(net124),
    .S1(net127),
    .X(_093_));
 sky130_fd_sc_hd__or4_1 _290_ (.A(net18),
    .B(net19),
    .C(net17),
    .D(net20),
    .X(_094_));
 sky130_fd_sc_hd__nor2_1 _292_ (.A(net121),
    .B(_094_),
    .Y(_096_));
 sky130_fd_sc_hd__nand2_1 _293_ (.A(_093_),
    .B(_096_),
    .Y(_097_));
 sky130_fd_sc_hd__inv_2 _294_ (.A(net143),
    .Y(_098_));
 sky130_fd_sc_hd__nor4b_1 _295_ (.A(net109),
    .B(net104),
    .C(net16),
    .D_N(net118),
    .Y(_099_));
 sky130_fd_sc_hd__and2_1 _296_ (.A(_098_),
    .B(_099_),
    .X(_100_));
 sky130_fd_sc_hd__a21boi_0 _297_ (.A1(_091_),
    .A2(_097_),
    .B1_N(_100_),
    .Y(_101_));
 sky130_fd_sc_hd__mux2i_1 _298_ (.A0(net11),
    .A1(net138),
    .S(net130),
    .Y(_102_));
 sky130_fd_sc_hd__nand3_1 _300_ (.A(_046_),
    .B(net143),
    .C(_099_),
    .Y(_104_));
 sky130_fd_sc_hd__nor2b_1 _301_ (.A(net102),
    .B_N(net107),
    .Y(_105_));
 sky130_fd_sc_hd__inv_1 _302_ (.A(_027_),
    .Y(_106_));
 sky130_fd_sc_hd__inv_2 _303_ (.A(net11),
    .Y(_025_));
 sky130_fd_sc_hd__mux4_2 _304_ (.A0(_106_),
    .A1(_029_),
    .A2(_025_),
    .A3(_028_),
    .S0(_098_),
    .S1(net117),
    .X(_107_));
 sky130_fd_sc_hd__a21oi_1 _305_ (.A1(_024_),
    .A2(_020_),
    .B1(_023_),
    .Y(_108_));
 sky130_fd_sc_hd__or2_0 _306_ (.A(_024_),
    .B(_023_),
    .X(_109_));
 sky130_fd_sc_hd__mux2i_1 _307_ (.A0(_108_),
    .A1(_109_),
    .S(_059_),
    .Y(_110_));
 sky130_fd_sc_hd__a22oi_1 _308_ (.A1(_105_),
    .A2(_107_),
    .B1(_110_),
    .B2(_076_),
    .Y(_111_));
 sky130_fd_sc_hd__o41ai_1 _309_ (.A1(net124),
    .A2(_094_),
    .A3(_102_),
    .A4(_104_),
    .B1(_111_),
    .Y(_112_));
 sky130_fd_sc_hd__a211o_1 _310_ (.A1(_076_),
    .A2(_083_),
    .B1(_101_),
    .C1(_112_),
    .X(net27));
 sky130_fd_sc_hd__inv_2 _311_ (.A(net5),
    .Y(_006_));
 sky130_fd_sc_hd__mux2i_1 _312_ (.A0(net99),
    .A1(net5),
    .S(net130),
    .Y(_113_));
 sky130_fd_sc_hd__nor3_1 _313_ (.A(net124),
    .B(_094_),
    .C(_113_),
    .Y(_114_));
 sky130_fd_sc_hd__mux4_2 _314_ (.A0(net140),
    .A1(net94),
    .A2(net89),
    .A3(net96),
    .S0(net124),
    .S1(net129),
    .X(_115_));
 sky130_fd_sc_hd__a22o_1 _315_ (.A1(net120),
    .A2(_114_),
    .B1(_115_),
    .B2(_096_),
    .X(_116_));
 sky130_fd_sc_hd__nor2b_1 _316_ (.A(_001_),
    .B_N(_012_),
    .Y(_117_));
 sky130_fd_sc_hd__o2111ai_1 _317_ (.A1(_056_),
    .A2(_117_),
    .B1(_021_),
    .C1(_018_),
    .D1(_011_),
    .Y(_118_));
 sky130_fd_sc_hd__and3_1 _318_ (.A(_021_),
    .B(_018_),
    .C(_010_),
    .X(_119_));
 sky130_fd_sc_hd__a21oi_1 _319_ (.A1(_021_),
    .A2(_017_),
    .B1(_119_),
    .Y(_120_));
 sky130_fd_sc_hd__nand3b_1 _320_ (.A_N(_020_),
    .B(_118_),
    .C(_120_),
    .Y(_121_));
 sky130_fd_sc_hd__xor2_1 _321_ (.A(_024_),
    .B(_121_),
    .X(_122_));
 sky130_fd_sc_hd__nand2b_1 _322_ (.A_N(net102),
    .B(net107),
    .Y(_123_));
 sky130_fd_sc_hd__nor2_1 _324_ (.A(_033_),
    .B(net143),
    .Y(_125_));
 sky130_fd_sc_hd__a21oi_1 _325_ (.A1(net143),
    .A2(net141),
    .B1(_125_),
    .Y(_126_));
 sky130_fd_sc_hd__nor2_1 _326_ (.A(_034_),
    .B(net143),
    .Y(_127_));
 sky130_fd_sc_hd__a211oi_1 _327_ (.A1(net143),
    .A2(_032_),
    .B1(_127_),
    .C1(net110),
    .Y(_128_));
 sky130_fd_sc_hd__a21oi_1 _328_ (.A1(net110),
    .A2(_126_),
    .B1(_128_),
    .Y(_129_));
 sky130_fd_sc_hd__mux2i_1 _329_ (.A0(net140),
    .A1(net138),
    .S(net124),
    .Y(_130_));
 sky130_fd_sc_hd__nor2_1 _330_ (.A(net125),
    .B(_130_),
    .Y(_131_));
 sky130_fd_sc_hd__nor3_1 _331_ (.A(_008_),
    .B(_025_),
    .C(net124),
    .Y(_132_));
 sky130_fd_sc_hd__o21ai_0 _332_ (.A1(_131_),
    .A2(_132_),
    .B1(_085_),
    .Y(_133_));
 sky130_fd_sc_hd__o22ai_1 _333_ (.A1(_123_),
    .A2(_129_),
    .B1(_133_),
    .B2(_104_),
    .Y(_134_));
 sky130_fd_sc_hd__a221o_1 _334_ (.A1(_100_),
    .A2(_116_),
    .B1(_122_),
    .B2(_076_),
    .C1(_134_),
    .X(net26));
 sky130_fd_sc_hd__inv_2 _335_ (.A(net16),
    .Y(_041_));
 sky130_fd_sc_hd__inv_2 _336_ (.A(net10),
    .Y(_030_));
 sky130_fd_sc_hd__o21ai_0 _337_ (.A1(_010_),
    .A2(_077_),
    .B1(_018_),
    .Y(_135_));
 sky130_fd_sc_hd__nor2_1 _338_ (.A(_021_),
    .B(_017_),
    .Y(_136_));
 sky130_fd_sc_hd__nand2_1 _339_ (.A(_135_),
    .B(_136_),
    .Y(_137_));
 sky130_fd_sc_hd__nand2b_1 _340_ (.A_N(net130),
    .B(net88),
    .Y(_138_));
 sky130_fd_sc_hd__o21ai_0 _341_ (.A1(_008_),
    .A2(_030_),
    .B1(_138_),
    .Y(_139_));
 sky130_fd_sc_hd__nand2_1 _342_ (.A(net124),
    .B(_102_),
    .Y(_140_));
 sky130_fd_sc_hd__o21ai_0 _343_ (.A1(net124),
    .A2(_139_),
    .B1(_140_),
    .Y(_141_));
 sky130_fd_sc_hd__nor2_1 _344_ (.A(_038_),
    .B(net143),
    .Y(_142_));
 sky130_fd_sc_hd__a21oi_1 _345_ (.A1(net143),
    .A2(net90),
    .B1(_142_),
    .Y(_143_));
 sky130_fd_sc_hd__nor2_1 _346_ (.A(_039_),
    .B(net143),
    .Y(_144_));
 sky130_fd_sc_hd__a211oi_1 _347_ (.A1(net143),
    .A2(_037_),
    .B1(_144_),
    .C1(net111),
    .Y(_145_));
 sky130_fd_sc_hd__a21oi_1 _348_ (.A1(net110),
    .A2(_143_),
    .B1(_145_),
    .Y(_146_));
 sky130_fd_sc_hd__o32ai_1 _349_ (.A1(_094_),
    .A2(_104_),
    .A3(_141_),
    .B1(_146_),
    .B2(_123_),
    .Y(_147_));
 sky130_fd_sc_hd__nand2_1 _350_ (.A(net128),
    .B(net94),
    .Y(_148_));
 sky130_fd_sc_hd__a21oi_1 _351_ (.A1(_138_),
    .A2(_148_),
    .B1(_094_),
    .Y(_149_));
 sky130_fd_sc_hd__nor2_1 _352_ (.A(net124),
    .B(_094_),
    .Y(_150_));
 sky130_fd_sc_hd__mux2i_1 _353_ (.A0(net96),
    .A1(net99),
    .S(net130),
    .Y(_151_));
 sky130_fd_sc_hd__o21ai_1 _354_ (.A1(_094_),
    .A2(_151_),
    .B1(net124),
    .Y(_152_));
 sky130_fd_sc_hd__a32o_1 _355_ (.A1(_008_),
    .A2(net5),
    .A3(_150_),
    .B1(_152_),
    .B2(_046_),
    .X(_153_));
 sky130_fd_sc_hd__o311a_1 _356_ (.A1(net121),
    .A2(net124),
    .A3(_149_),
    .B1(_153_),
    .C1(_100_),
    .X(_154_));
 sky130_fd_sc_hd__a311o_1 _357_ (.A1(_076_),
    .A2(_079_),
    .A3(_137_),
    .B1(_147_),
    .C1(_154_),
    .X(net25));
 sky130_fd_sc_hd__inv_2 _358_ (.A(net9),
    .Y(_035_));
 sky130_fd_sc_hd__or3_1 _359_ (.A(net107),
    .B(net116),
    .C(net102),
    .X(_155_));
 sky130_fd_sc_hd__o21ai_0 _360_ (.A1(_056_),
    .A2(_117_),
    .B1(_011_),
    .Y(_156_));
 sky130_fd_sc_hd__nand2b_1 _361_ (.A_N(_010_),
    .B(_156_),
    .Y(_157_));
 sky130_fd_sc_hd__xnor2_1 _362_ (.A(_018_),
    .B(_157_),
    .Y(_158_));
 sky130_fd_sc_hd__inv_2 _363_ (.A(net6),
    .Y(_000_));
 sky130_fd_sc_hd__nor2_1 _364_ (.A(net93),
    .B(net124),
    .Y(_159_));
 sky130_fd_sc_hd__a211o_1 _365_ (.A1(_000_),
    .A2(net124),
    .B1(_159_),
    .C1(net125),
    .X(_160_));
 sky130_fd_sc_hd__o21ai_0 _366_ (.A1(_008_),
    .A2(_087_),
    .B1(_160_),
    .Y(_161_));
 sky130_fd_sc_hd__and3_1 _367_ (.A(_046_),
    .B(_098_),
    .C(_099_),
    .X(_162_));
 sky130_fd_sc_hd__nand2_1 _369_ (.A(net143),
    .B(_042_),
    .Y(_164_));
 sky130_fd_sc_hd__o21ai_0 _370_ (.A1(_044_),
    .A2(net143),
    .B1(_164_),
    .Y(_165_));
 sky130_fd_sc_hd__nand2_1 _371_ (.A(net143),
    .B(net91),
    .Y(_166_));
 sky130_fd_sc_hd__o211ai_1 _372_ (.A1(_043_),
    .A2(net143),
    .B1(_166_),
    .C1(net116),
    .Y(_167_));
 sky130_fd_sc_hd__o21ai_0 _373_ (.A1(net111),
    .A2(_165_),
    .B1(_167_),
    .Y(_168_));
 sky130_fd_sc_hd__a32oi_1 _374_ (.A1(_085_),
    .A2(_161_),
    .A3(_162_),
    .B1(_105_),
    .B2(_168_),
    .Y(_169_));
 sky130_fd_sc_hd__nand2_1 _375_ (.A(net143),
    .B(_099_),
    .Y(_170_));
 sky130_fd_sc_hd__mux4_2 _376_ (.A0(net94),
    .A1(net140),
    .A2(net89),
    .A3(net11),
    .S0(net124),
    .S1(net128),
    .X(_171_));
 sky130_fd_sc_hd__and2_0 _377_ (.A(_046_),
    .B(_171_),
    .X(_172_));
 sky130_fd_sc_hd__a31oi_1 _378_ (.A1(net119),
    .A2(net136),
    .A3(_067_),
    .B1(_172_),
    .Y(_173_));
 sky130_fd_sc_hd__or3_1 _379_ (.A(_094_),
    .B(_170_),
    .C(_173_),
    .X(_174_));
 sky130_fd_sc_hd__o211ai_1 _380_ (.A1(_155_),
    .A2(_158_),
    .B1(_169_),
    .C1(_174_),
    .Y(net24));
 sky130_fd_sc_hd__inv_2 _381_ (.A(net92),
    .Y(_040_));
 sky130_fd_sc_hd__mux4_2 _382_ (.A0(net95),
    .A1(net89),
    .A2(net94),
    .A3(net140),
    .S0(net124),
    .S1(net130),
    .X(_175_));
 sky130_fd_sc_hd__o21ai_0 _383_ (.A1(net124),
    .A2(_102_),
    .B1(net120),
    .Y(_176_));
 sky130_fd_sc_hd__o21ai_0 _384_ (.A1(net120),
    .A2(_175_),
    .B1(_176_),
    .Y(_177_));
 sky130_fd_sc_hd__inv_1 _385_ (.A(_047_),
    .Y(_178_));
 sky130_fd_sc_hd__mux4_2 _386_ (.A0(_049_),
    .A1(_178_),
    .A2(_048_),
    .A3(_045_),
    .S0(net143),
    .S1(net116),
    .X(_179_));
 sky130_fd_sc_hd__xnor2_1 _387_ (.A(_011_),
    .B(_003_),
    .Y(_180_));
 sky130_fd_sc_hd__a22oi_1 _388_ (.A1(_105_),
    .A2(_179_),
    .B1(_180_),
    .B2(_076_),
    .Y(_181_));
 sky130_fd_sc_hd__nand3_1 _389_ (.A(_085_),
    .B(_090_),
    .C(_162_),
    .Y(_182_));
 sky130_fd_sc_hd__o311ai_0 _390_ (.A1(_094_),
    .A2(_170_),
    .A3(_177_),
    .B1(_181_),
    .C1(_182_),
    .Y(net23));
 sky130_fd_sc_hd__o211ai_1 _391_ (.A1(_131_),
    .A2(_132_),
    .B1(net119),
    .C1(_085_),
    .Y(_183_));
 sky130_fd_sc_hd__mux4_2 _392_ (.A0(net99),
    .A1(net94),
    .A2(net96),
    .A3(net89),
    .S0(net124),
    .S1(net130),
    .X(_184_));
 sky130_fd_sc_hd__nand2_1 _393_ (.A(_096_),
    .B(_184_),
    .Y(_185_));
 sky130_fd_sc_hd__a21oi_1 _394_ (.A1(_183_),
    .A2(_185_),
    .B1(_170_),
    .Y(_186_));
 sky130_fd_sc_hd__nor2_1 _395_ (.A(net105),
    .B(_004_),
    .Y(_187_));
 sky130_fd_sc_hd__a31oi_1 _396_ (.A1(net106),
    .A2(_098_),
    .A3(_052_),
    .B1(_187_),
    .Y(_188_));
 sky130_fd_sc_hd__nor2_1 _397_ (.A(net143),
    .B(_051_),
    .Y(_189_));
 sky130_fd_sc_hd__a21oi_1 _398_ (.A1(net143),
    .A2(net97),
    .B1(_189_),
    .Y(_190_));
 sky130_fd_sc_hd__nor3_1 _399_ (.A(net115),
    .B(_098_),
    .C(_050_),
    .Y(_191_));
 sky130_fd_sc_hd__a21oi_1 _400_ (.A1(net115),
    .A2(_190_),
    .B1(_191_),
    .Y(_192_));
 sky130_fd_sc_hd__o32ai_1 _401_ (.A1(net115),
    .A2(net101),
    .A3(_188_),
    .B1(_192_),
    .B2(_123_),
    .Y(_193_));
 sky130_fd_sc_hd__a211o_1 _402_ (.A1(_114_),
    .A2(_162_),
    .B1(_186_),
    .C1(_193_),
    .X(net22));
 sky130_fd_sc_hd__nand2b_1 _403_ (.A_N(net107),
    .B(net102),
    .Y(_194_));
 sky130_fd_sc_hd__nand4_1 _404_ (.A(_045_),
    .B(_030_),
    .C(_040_),
    .D(_000_),
    .Y(_195_));
 sky130_fd_sc_hd__nand4_1 _405_ (.A(_025_),
    .B(_098_),
    .C(_035_),
    .D(_060_),
    .Y(_196_));
 sky130_fd_sc_hd__nor4_1 _406_ (.A(net116),
    .B(_194_),
    .C(_195_),
    .D(_196_),
    .Y(_197_));
 sky130_fd_sc_hd__a31oi_1 _407_ (.A1(net113),
    .A2(net143),
    .A3(_105_),
    .B1(_197_),
    .Y(_198_));
 sky130_fd_sc_hd__nand4_1 _408_ (.A(net5),
    .B(_067_),
    .C(_085_),
    .D(_162_),
    .Y(_199_));
 sky130_fd_sc_hd__mux2i_1 _409_ (.A0(_055_),
    .A1(_054_),
    .S(net115),
    .Y(_200_));
 sky130_fd_sc_hd__nor3_1 _410_ (.A(net143),
    .B(_123_),
    .C(_200_),
    .Y(_201_));
 sky130_fd_sc_hd__inv_1 _411_ (.A(_053_),
    .Y(_202_));
 sky130_fd_sc_hd__nor2_1 _412_ (.A(net106),
    .B(_007_),
    .Y(_203_));
 sky130_fd_sc_hd__a31oi_1 _413_ (.A1(net106),
    .A2(_202_),
    .A3(net143),
    .B1(_203_),
    .Y(_204_));
 sky130_fd_sc_hd__nor3_1 _414_ (.A(net114),
    .B(net101),
    .C(_204_),
    .Y(_205_));
 sky130_fd_sc_hd__nand2_1 _415_ (.A(_037_),
    .B(_047_),
    .Y(_206_));
 sky130_fd_sc_hd__nand4_1 _416_ (.A(_042_),
    .B(_050_),
    .C(_062_),
    .D(_032_),
    .Y(_207_));
 sky130_fd_sc_hd__nand4b_1 _417_ (.A_N(net143),
    .B(_053_),
    .C(net116),
    .D(_027_),
    .Y(_208_));
 sky130_fd_sc_hd__or3_1 _418_ (.A(_206_),
    .B(_207_),
    .C(_208_),
    .X(_209_));
 sky130_fd_sc_hd__nor4_1 _419_ (.A(_064_),
    .B(_049_),
    .C(_052_),
    .D(_055_),
    .Y(_210_));
 sky130_fd_sc_hd__nor4_1 _420_ (.A(_029_),
    .B(_034_),
    .C(_039_),
    .D(_044_),
    .Y(_211_));
 sky130_fd_sc_hd__nand4b_1 _421_ (.A_N(net115),
    .B(net143),
    .C(_210_),
    .D(_211_),
    .Y(_212_));
 sky130_fd_sc_hd__a21oi_1 _422_ (.A1(_209_),
    .A2(_212_),
    .B1(_194_),
    .Y(_213_));
 sky130_fd_sc_hd__nor3_1 _423_ (.A(_201_),
    .B(_205_),
    .C(_213_),
    .Y(_214_));
 sky130_fd_sc_hd__o2111ai_1 _424_ (.A1(net124),
    .A2(_139_),
    .B1(_140_),
    .C1(_085_),
    .D1(net119),
    .Y(_215_));
 sky130_fd_sc_hd__mux4_2 _425_ (.A0(net5),
    .A1(net99),
    .A2(net7),
    .A3(net93),
    .S0(net126),
    .S1(net124),
    .X(_216_));
 sky130_fd_sc_hd__nand2_1 _426_ (.A(_096_),
    .B(_216_),
    .Y(_217_));
 sky130_fd_sc_hd__a21o_1 _427_ (.A1(_215_),
    .A2(_217_),
    .B1(_170_),
    .X(_218_));
 sky130_fd_sc_hd__o2111ai_1 _428_ (.A1(net5),
    .A2(_198_),
    .B1(_199_),
    .C1(_214_),
    .D1(_218_),
    .Y(net21));
 sky130_fd_sc_hd__inv_2 _429_ (.A(net124),
    .Y(_013_));
 sky130_fd_sc_hd__a21oi_1 _430_ (.A1(_014_),
    .A2(_068_),
    .B1(net87),
    .Y(_219_));
 sky130_fd_sc_hd__xnor2_1 _431_ (.A(net17),
    .B(_219_),
    .Y(_019_));
 sky130_fd_sc_hd__a21oi_1 _432_ (.A1(_046_),
    .A2(_067_),
    .B1(net87),
    .Y(_220_));
 sky130_fd_sc_hd__xnor2_1 _433_ (.A(net16),
    .B(_220_),
    .Y(_016_));
 sky130_fd_sc_hd__nor2_1 _434_ (.A(net18),
    .B(net17),
    .Y(_221_));
 sky130_fd_sc_hd__a31oi_1 _435_ (.A1(_014_),
    .A2(_068_),
    .A3(_221_),
    .B1(net87),
    .Y(_222_));
 sky130_fd_sc_hd__xnor2_1 _436_ (.A(net19),
    .B(_222_),
    .Y(_057_));
 sky130_fd_sc_hd__nor2_1 _437_ (.A(_014_),
    .B(net87),
    .Y(_223_));
 sky130_fd_sc_hd__xnor2_1 _438_ (.A(net123),
    .B(_223_),
    .Y(_009_));
 sky130_fd_sc_hd__mux2i_1 _439_ (.A0(_015_),
    .A1(net124),
    .S(net87),
    .Y(_005_));
 sky130_fd_sc_hd__inv_1 _440_ (.A(_005_),
    .Y(_002_));
 sky130_fd_sc_hd__nor3_1 _441_ (.A(_020_),
    .B(_023_),
    .C(_058_),
    .Y(_224_));
 sky130_fd_sc_hd__a21oi_1 _442_ (.A1(_059_),
    .A2(_109_),
    .B1(_058_),
    .Y(_225_));
 sky130_fd_sc_hd__a31oi_1 _443_ (.A1(_118_),
    .A2(_120_),
    .A3(_224_),
    .B1(_225_),
    .Y(_226_));
 sky130_fd_sc_hd__xor2_1 _444_ (.A(net133),
    .B(net20),
    .X(_227_));
 sky130_fd_sc_hd__a41oi_1 _445_ (.A1(_026_),
    .A2(_067_),
    .A3(_068_),
    .A4(_221_),
    .B1(net87),
    .Y(_228_));
 sky130_fd_sc_hd__xnor2_1 _446_ (.A(_227_),
    .B(_228_),
    .Y(_229_));
 sky130_fd_sc_hd__xnor2_1 _447_ (.A(_226_),
    .B(_229_),
    .Y(_230_));
 sky130_fd_sc_hd__nand2_1 _448_ (.A(net143),
    .B(_062_),
    .Y(_231_));
 sky130_fd_sc_hd__o21ai_0 _449_ (.A1(_064_),
    .A2(net143),
    .B1(_231_),
    .Y(_232_));
 sky130_fd_sc_hd__nand2_1 _450_ (.A(net143),
    .B(net134),
    .Y(_233_));
 sky130_fd_sc_hd__o211ai_1 _451_ (.A1(_063_),
    .A2(net143),
    .B1(_233_),
    .C1(net112),
    .Y(_234_));
 sky130_fd_sc_hd__o21ai_0 _452_ (.A1(net112),
    .A2(_232_),
    .B1(_234_),
    .Y(_235_));
 sky130_fd_sc_hd__nand3_1 _453_ (.A(net138),
    .B(_067_),
    .C(_085_),
    .Y(_236_));
 sky130_fd_sc_hd__nor2_1 _454_ (.A(_104_),
    .B(_236_),
    .Y(_237_));
 sky130_fd_sc_hd__a21oi_1 _455_ (.A1(_105_),
    .A2(_235_),
    .B1(_237_),
    .Y(_238_));
 sky130_fd_sc_hd__mux4_2 _456_ (.A0(net137),
    .A1(net139),
    .A2(net11),
    .A3(net89),
    .S0(net124),
    .S1(net127),
    .X(_239_));
 sky130_fd_sc_hd__nand2b_1 _457_ (.A_N(_239_),
    .B(_046_),
    .Y(_240_));
 sky130_fd_sc_hd__o2111ai_1 _458_ (.A1(_046_),
    .A2(_161_),
    .B1(_240_),
    .C1(_100_),
    .D1(_085_),
    .Y(_241_));
 sky130_fd_sc_hd__o211ai_1 _459_ (.A1(_155_),
    .A2(_230_),
    .B1(_238_),
    .C1(_241_),
    .Y(net28));
 sky130_fd_sc_hd__fa_1 _460_ (.A(_000_),
    .B(_001_),
    .CIN(_002_),
    .COUT(_003_),
    .SUM(_004_));
 sky130_fd_sc_hd__ha_1 _461_ (.A(_006_),
    .B(net132),
    .COUT(_001_),
    .SUM(_007_));
 sky130_fd_sc_hd__ha_1 _462_ (.A(net7),
    .B(_009_),
    .COUT(_010_),
    .SUM(_011_));
 sky130_fd_sc_hd__ha_1 _463_ (.A(_013_),
    .B(_008_),
    .COUT(_014_),
    .SUM(_015_));
 sky130_fd_sc_hd__ha_1 _464_ (.A(net8),
    .B(_016_),
    .COUT(_017_),
    .SUM(_018_));
 sky130_fd_sc_hd__ha_1 _465_ (.A(net9),
    .B(_019_),
    .COUT(_020_),
    .SUM(_021_));
 sky130_fd_sc_hd__ha_1 _466_ (.A(net10),
    .B(_022_),
    .COUT(_023_),
    .SUM(_024_));
 sky130_fd_sc_hd__ha_1 _467_ (.A(_025_),
    .B(_026_),
    .COUT(_027_),
    .SUM(_028_));
 sky130_fd_sc_hd__ha_1 _468_ (.A(net11),
    .B(net19),
    .COUT(_029_),
    .SUM(_243_));
 sky130_fd_sc_hd__ha_1 _469_ (.A(_030_),
    .B(_031_),
    .COUT(_032_),
    .SUM(_033_));
 sky130_fd_sc_hd__ha_1 _470_ (.A(net142),
    .B(net18),
    .COUT(_034_),
    .SUM(_244_));
 sky130_fd_sc_hd__ha_1 _471_ (.A(_035_),
    .B(_036_),
    .COUT(_037_),
    .SUM(_038_));
 sky130_fd_sc_hd__ha_1 _472_ (.A(net90),
    .B(net17),
    .COUT(_039_),
    .SUM(_245_));
 sky130_fd_sc_hd__ha_1 _473_ (.A(_040_),
    .B(_041_),
    .COUT(_042_),
    .SUM(_043_));
 sky130_fd_sc_hd__ha_1 _474_ (.A(net92),
    .B(net16),
    .COUT(_044_),
    .SUM(_246_));
 sky130_fd_sc_hd__ha_1 _475_ (.A(_045_),
    .B(_046_),
    .COUT(_047_),
    .SUM(_048_));
 sky130_fd_sc_hd__ha_1 _476_ (.A(net7),
    .B(net122),
    .COUT(_049_),
    .SUM(_247_));
 sky130_fd_sc_hd__ha_1 _477_ (.A(_000_),
    .B(_013_),
    .COUT(_050_),
    .SUM(_051_));
 sky130_fd_sc_hd__ha_1 _478_ (.A(net98),
    .B(net124),
    .COUT(_052_),
    .SUM(_248_));
 sky130_fd_sc_hd__ha_1 _479_ (.A(_006_),
    .B(_008_),
    .COUT(_053_),
    .SUM(_054_));
 sky130_fd_sc_hd__ha_1 _480_ (.A(net5),
    .B(net131),
    .COUT(_055_),
    .SUM(_249_));
 sky130_fd_sc_hd__ha_1 _481_ (.A(net100),
    .B(_005_),
    .COUT(_056_),
    .SUM(_012_));
 sky130_fd_sc_hd__ha_1 _482_ (.A(net11),
    .B(_057_),
    .COUT(_058_),
    .SUM(_059_));
 sky130_fd_sc_hd__ha_1 _483_ (.A(_060_),
    .B(_061_),
    .COUT(_062_),
    .SUM(_063_));
 sky130_fd_sc_hd__ha_1 _484_ (.A(net135),
    .B(net20),
    .COUT(_064_),
    .SUM(_250_));
 sky130_fd_sc_hd__buf_1 input1 (.A(alu_op_i[0]),
    .X(net1));
 sky130_fd_sc_hd__buf_1 input10 (.A(opd_a_i[5]),
    .X(net10));
 sky130_fd_sc_hd__buf_1 input11 (.A(opd_a_i[6]),
    .X(net11));
 sky130_fd_sc_hd__buf_1 input12 (.A(opd_a_i[7]),
    .X(net12));
 sky130_fd_sc_hd__buf_1 input13 (.A(opd_b_i[0]),
    .X(net13));
 sky130_fd_sc_hd__buf_1 input14 (.A(opd_b_i[1]),
    .X(net14));
 sky130_fd_sc_hd__buf_1 input15 (.A(opd_b_i[2]),
    .X(net15));
 sky130_fd_sc_hd__buf_1 input16 (.A(opd_b_i[3]),
    .X(net16));
 sky130_fd_sc_hd__buf_1 input17 (.A(opd_b_i[4]),
    .X(net17));
 sky130_fd_sc_hd__buf_1 input18 (.A(opd_b_i[5]),
    .X(net18));
 sky130_fd_sc_hd__buf_1 input19 (.A(opd_b_i[6]),
    .X(net19));
 sky130_fd_sc_hd__buf_1 input2 (.A(alu_op_i[1]),
    .X(net2));
 sky130_fd_sc_hd__buf_1 input20 (.A(opd_b_i[7]),
    .X(net20));
 sky130_fd_sc_hd__buf_1 input3 (.A(alu_op_i[2]),
    .X(net3));
 sky130_fd_sc_hd__buf_1 input4 (.A(alu_op_i[3]),
    .X(net4));
 sky130_fd_sc_hd__buf_1 input5 (.A(opd_a_i[0]),
    .X(net5));
 sky130_fd_sc_hd__buf_1 input6 (.A(opd_a_i[1]),
    .X(net6));
 sky130_fd_sc_hd__buf_1 input7 (.A(opd_a_i[2]),
    .X(net7));
 sky130_fd_sc_hd__buf_1 input8 (.A(opd_a_i[3]),
    .X(net8));
 sky130_fd_sc_hd__buf_1 input9 (.A(opd_a_i[4]),
    .X(net9));
 sky130_fd_sc_hd__buf_1 output21 (.A(net21),
    .X(res_o[0]));
 sky130_fd_sc_hd__buf_1 output22 (.A(net22),
    .X(res_o[1]));
 sky130_fd_sc_hd__buf_1 output23 (.A(net23),
    .X(res_o[2]));
 sky130_fd_sc_hd__buf_1 output24 (.A(net24),
    .X(res_o[3]));
 sky130_fd_sc_hd__buf_1 output25 (.A(net25),
    .X(res_o[4]));
 sky130_fd_sc_hd__buf_1 output26 (.A(net26),
    .X(res_o[5]));
 sky130_fd_sc_hd__buf_1 output27 (.A(net27),
    .X(res_o[6]));
 sky130_fd_sc_hd__buf_1 output28 (.A(net28),
    .X(res_o[7]));
 sky130_fd_sc_hd__buf_4 place100 (.A(net6),
    .X(net100));
 sky130_fd_sc_hd__buf_4 place101 (.A(net102),
    .X(net101));
 sky130_fd_sc_hd__buf_4 place102 (.A(net103),
    .X(net102));
 sky130_fd_sc_hd__buf_4 place103 (.A(net104),
    .X(net103));
 sky130_fd_sc_hd__buf_4 place104 (.A(net4),
    .X(net104));
 sky130_fd_sc_hd__buf_4 place105 (.A(net107),
    .X(net105));
 sky130_fd_sc_hd__buf_4 place106 (.A(net107),
    .X(net106));
 sky130_fd_sc_hd__buf_4 place107 (.A(net108),
    .X(net107));
 sky130_fd_sc_hd__buf_4 place108 (.A(net109),
    .X(net108));
 sky130_fd_sc_hd__buf_4 place109 (.A(net3),
    .X(net109));
 sky130_fd_sc_hd__buf_4 place110 (.A(net117),
    .X(net110));
 sky130_fd_sc_hd__buf_4 place111 (.A(net117),
    .X(net111));
 sky130_fd_sc_hd__buf_4 place112 (.A(net116),
    .X(net112));
 sky130_fd_sc_hd__buf_4 place113 (.A(net115),
    .X(net113));
 sky130_fd_sc_hd__buf_4 place114 (.A(net115),
    .X(net114));
 sky130_fd_sc_hd__buf_4 place115 (.A(net116),
    .X(net115));
 sky130_fd_sc_hd__buf_4 place116 (.A(net117),
    .X(net116));
 sky130_fd_sc_hd__buf_4 place117 (.A(net118),
    .X(net117));
 sky130_fd_sc_hd__buf_4 place118 (.A(net2),
    .X(net118));
 sky130_fd_sc_hd__buf_4 place119 (.A(net121),
    .X(net119));
 sky130_fd_sc_hd__buf_4 place120 (.A(net121),
    .X(net120));
 sky130_fd_sc_hd__buf_4 place121 (.A(net122),
    .X(net121));
 sky130_fd_sc_hd__buf_4 place122 (.A(net123),
    .X(net122));
 sky130_fd_sc_hd__buf_4 place123 (.A(net15),
    .X(net123));
 sky130_fd_sc_hd__buf_4 place124 (.A(net14),
    .X(net124));
 sky130_fd_sc_hd__buf_4 place125 (.A(net130),
    .X(net125));
 sky130_fd_sc_hd__buf_4 place126 (.A(net130),
    .X(net126));
 sky130_fd_sc_hd__buf_4 place127 (.A(net128),
    .X(net127));
 sky130_fd_sc_hd__buf_4 place128 (.A(net130),
    .X(net128));
 sky130_fd_sc_hd__buf_4 place129 (.A(net130),
    .X(net129));
 sky130_fd_sc_hd__buf_4 place130 (.A(net13),
    .X(net130));
 sky130_fd_sc_hd__buf_4 place131 (.A(net132),
    .X(net131));
 sky130_fd_sc_hd__buf_4 place132 (.A(net13),
    .X(net132));
 sky130_fd_sc_hd__buf_4 place133 (.A(net12),
    .X(net133));
 sky130_fd_sc_hd__buf_4 place134 (.A(net135),
    .X(net134));
 sky130_fd_sc_hd__buf_4 place135 (.A(net12),
    .X(net135));
 sky130_fd_sc_hd__buf_4 place136 (.A(net137),
    .X(net136));
 sky130_fd_sc_hd__buf_4 place137 (.A(net138),
    .X(net137));
 sky130_fd_sc_hd__buf_4 place138 (.A(net12),
    .X(net138));
 sky130_fd_sc_hd__buf_4 place139 (.A(net140),
    .X(net139));
 sky130_fd_sc_hd__buf_4 place140 (.A(net10),
    .X(net140));
 sky130_fd_sc_hd__buf_4 place141 (.A(net142),
    .X(net141));
 sky130_fd_sc_hd__buf_4 place142 (.A(net10),
    .X(net142));
 sky130_fd_sc_hd__buf_4 place143 (.A(net1),
    .X(net143));
 sky130_fd_sc_hd__buf_4 place87 (.A(_071_),
    .X(net87));
 sky130_fd_sc_hd__buf_4 place88 (.A(net89),
    .X(net88));
 sky130_fd_sc_hd__buf_4 place89 (.A(net9),
    .X(net89));
 sky130_fd_sc_hd__buf_4 place90 (.A(net9),
    .X(net90));
 sky130_fd_sc_hd__buf_4 place91 (.A(net92),
    .X(net91));
 sky130_fd_sc_hd__buf_4 place92 (.A(net8),
    .X(net92));
 sky130_fd_sc_hd__buf_4 place93 (.A(net94),
    .X(net93));
 sky130_fd_sc_hd__buf_4 place94 (.A(net8),
    .X(net94));
 sky130_fd_sc_hd__buf_4 place95 (.A(net96),
    .X(net95));
 sky130_fd_sc_hd__buf_4 place96 (.A(net7),
    .X(net96));
 sky130_fd_sc_hd__buf_4 place97 (.A(net98),
    .X(net97));
 sky130_fd_sc_hd__buf_4 place98 (.A(net6),
    .X(net98));
 sky130_fd_sc_hd__buf_4 place99 (.A(net100),
    .X(net99));
endmodule
