module chipyard_smallboom_alu_slice (clock,
    reset,
    result_valid,
    valid,
    a,
    b,
    op,
    result);
 input clock;
 input reset;
 output result_valid;
 input valid;
 input [7:0] a;
 input [7:0] b;
 input [3:0] op;
 output [7:0] result;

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
 wire _074_;
 wire _075_;
 wire _077_;
 wire _078_;
 wire _079_;
 wire _080_;
 wire _081_;
 wire _082_;
 wire _084_;
 wire _085_;
 wire _086_;
 wire _087_;
 wire _088_;
 wire _089_;
 wire _090_;
 wire _091_;
 wire _092_;
 wire _093_;
 wire _094_;
 wire _095_;
 wire _097_;
 wire _098_;
 wire _099_;
 wire _100_;
 wire _101_;
 wire _102_;
 wire _103_;
 wire _105_;
 wire _108_;
 wire _109_;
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
 wire _124_;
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
 wire _163_;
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
 wire _242_;
 wire _243_;
 wire _244_;
 wire _245_;
 wire _246_;
 wire _247_;
 wire _248_;
 wire _249_;
 wire _250_;
 wire _251_;
 wire _252_;
 wire _253_;
 wire _254_;
 wire _255_;
 wire _256_;
 wire _257_;
 wire _258_;
 wire _259_;
 wire _260_;
 wire _261_;
 wire _262_;
 wire _263_;
 wire _264_;
 wire _265_;
 wire _266_;
 wire _267_;
 wire _268_;
 wire _269_;
 wire _270_;
 wire _271_;
 wire _272_;
 wire _273_;
 wire _274_;
 wire _275_;
 wire _276_;
 wire _277_;
 wire _278_;
 wire _279_;
 wire _280_;
 wire _281_;
 wire _282_;
 wire _283_;
 wire _284_;
 wire _285_;
 wire _286_;
 wire _287_;
 wire _288_;
 wire _289_;
 wire _290_;
 wire _291_;
 wire _292_;
 wire _293_;
 wire _294_;
 wire _295_;
 wire _296_;
 wire _297_;
 wire _298_;
 wire _299_;
 wire _300_;
 wire _301_;
 wire _302_;
 wire _303_;
 wire _304_;
 wire _305_;
 wire _306_;
 wire _307_;
 wire _308_;
 wire _309_;
 wire _310_;
 wire _311_;
 wire _312_;
 wire _313_;
 wire _315_;
 wire _316_;
 wire _317_;
 wire _318_;
 wire _319_;
 wire _320_;
 wire _321_;
 wire _322_;
 wire _323_;
 wire _324_;
 wire _325_;
 wire _326_;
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
 wire net23;
 wire net24;
 wire net25;
 wire net26;
 wire net27;
 wire net28;
 wire net29;
 wire net30;
 wire net31;
 wire net22;
 wire net96;
 wire net110;
 wire net97;
 wire net108;
 wire net107;
 wire net98;
 wire net100;
 wire net99;
 wire net109;
 wire net102;
 wire net101;
 wire net103;
 wire net104;
 wire net105;
 wire net106;
 wire net115;
 wire net113;
 wire net114;
 wire net118;
 wire net117;
 wire net116;
 wire net119;
 wire net120;
 wire net124;
 wire net122;
 wire net121;
 wire net123;
 wire net125;
 wire net126;
 wire net129;
 wire net127;
 wire net128;
 wire net139;
 wire net131;
 wire net130;
 wire net134;
 wire net132;
 wire net133;
 wire net140;
 wire net137;
 wire net135;
 wire net136;
 wire net138;
 wire net141;
 wire clknet_1_0__leaf_clock;
 wire clknet_1_1__leaf_clock;
 wire clknet_0_clock;
 wire net93;
 wire net94;
 wire net95;
 wire net111;
 wire net112;

 sky130_fd_sc_hd__inv_2 _327_ (.A(net3),
    .Y(_050_));
 sky130_fd_sc_hd__inv_2 _328_ (.A(net16),
    .Y(_037_));
 sky130_fd_sc_hd__inv_2 _330_ (.A(net141),
    .Y(_007_));
 sky130_fd_sc_hd__inv_1 _331_ (.A(net15),
    .Y(_012_));
 sky130_fd_sc_hd__inv_2 _332_ (.A(net5),
    .Y(_040_));
 sky130_fd_sc_hd__inv_2 _334_ (.A(net12),
    .Y(_019_));
 sky130_fd_sc_hd__inv_2 _335_ (.A(net100),
    .Y(_026_));
 sky130_fd_sc_hd__inv_2 _336_ (.A(net7),
    .Y(_022_));
 sky130_fd_sc_hd__inv_2 _337_ (.A(net2),
    .Y(_003_));
 sky130_fd_sc_hd__inv_2 _338_ (.A(net14),
    .Y(_009_));
 sky130_fd_sc_hd__nor2_1 _340_ (.A(net101),
    .B(net21),
    .Y(_067_));
 sky130_fd_sc_hd__inv_2 _341_ (.A(net22),
    .Y(_068_));
 sky130_fd_sc_hd__nor2_1 _342_ (.A(_068_),
    .B(net21),
    .Y(_064_));
 sky130_fd_sc_hd__nor4_1 _348_ (.A(net119),
    .B(net112),
    .C(net129),
    .D(net120),
    .Y(_074_));
 sky130_fd_sc_hd__and2_1 _349_ (.A(_064_),
    .B(_074_),
    .X(_075_));
 sky130_fd_sc_hd__nand3_1 _351_ (.A(_053_),
    .B(_001_),
    .C(_028_),
    .Y(_077_));
 sky130_fd_sc_hd__a21oi_1 _352_ (.A1(_055_),
    .A2(_028_),
    .B1(_029_),
    .Y(_078_));
 sky130_fd_sc_hd__nand2_1 _353_ (.A(_017_),
    .B(_043_),
    .Y(_079_));
 sky130_fd_sc_hd__a21oi_1 _354_ (.A1(_077_),
    .A2(_078_),
    .B1(_079_),
    .Y(_080_));
 sky130_fd_sc_hd__a211oi_1 _355_ (.A1(_017_),
    .A2(_045_),
    .B1(_018_),
    .C1(_080_),
    .Y(_081_));
 sky130_fd_sc_hd__xnor2_1 _356_ (.A(_024_),
    .B(_081_),
    .Y(_082_));
 sky130_fd_sc_hd__nor4_1 _358_ (.A(net141),
    .B(net95),
    .C(net13),
    .D(net14),
    .Y(_084_));
 sky130_fd_sc_hd__mux2i_1 _359_ (.A0(net96),
    .A1(net7),
    .S(net94),
    .Y(_085_));
 sky130_fd_sc_hd__nor2_1 _360_ (.A(net134),
    .B(net140),
    .Y(_086_));
 sky130_fd_sc_hd__nor4b_1 _361_ (.A(net19),
    .B(net17),
    .C(net120),
    .D_N(net20),
    .Y(_087_));
 sky130_fd_sc_hd__nand2_1 _362_ (.A(_086_),
    .B(net93),
    .Y(_088_));
 sky130_fd_sc_hd__nor2_1 _363_ (.A(_085_),
    .B(_088_),
    .Y(_089_));
 sky130_fd_sc_hd__nor3b_1 _364_ (.A(_010_),
    .B(_011_),
    .C_N(_014_),
    .Y(_090_));
 sky130_fd_sc_hd__nor2b_1 _365_ (.A(_014_),
    .B_N(_010_),
    .Y(_091_));
 sky130_fd_sc_hd__nor4b_1 _366_ (.A(net115),
    .B(net20),
    .C(net120),
    .D_N(net17),
    .Y(_092_));
 sky130_fd_sc_hd__o21ai_0 _367_ (.A1(_090_),
    .A2(_091_),
    .B1(_092_),
    .Y(_093_));
 sky130_fd_sc_hd__nor2b_1 _368_ (.A(_023_),
    .B_N(net123),
    .Y(_094_));
 sky130_fd_sc_hd__nor2b_1 _369_ (.A(net123),
    .B_N(_025_),
    .Y(_095_));
 sky130_fd_sc_hd__nor2_1 _371_ (.A(net115),
    .B(net107),
    .Y(_097_));
 sky130_fd_sc_hd__o211ai_1 _372_ (.A1(_094_),
    .A2(_095_),
    .B1(net120),
    .C1(_097_),
    .Y(_098_));
 sky130_fd_sc_hd__nor2_1 _373_ (.A(net112),
    .B(net129),
    .Y(_099_));
 sky130_fd_sc_hd__nor2b_1 _374_ (.A(net120),
    .B_N(net119),
    .Y(_100_));
 sky130_fd_sc_hd__nand3_1 _375_ (.A(_024_),
    .B(_099_),
    .C(_100_),
    .Y(_101_));
 sky130_fd_sc_hd__nand3b_1 _376_ (.A_N(_086_),
    .B(net93),
    .C(net96),
    .Y(_102_));
 sky130_fd_sc_hd__nand4_1 _377_ (.A(_093_),
    .B(_098_),
    .C(_101_),
    .D(_102_),
    .Y(_103_));
 sky130_fd_sc_hd__or2_2 _379_ (.A(net13),
    .B(net14),
    .X(_105_));
 sky130_fd_sc_hd__mux2i_1 _382_ (.A0(net7),
    .A1(net96),
    .S(net95),
    .Y(_108_));
 sky130_fd_sc_hd__and4b_1 _383_ (.A_N(net20),
    .B(net17),
    .C(net120),
    .D(net19),
    .X(_109_));
 sky130_fd_sc_hd__nand2_1 _385_ (.A(_086_),
    .B(_109_),
    .Y(_111_));
 sky130_fd_sc_hd__nor4_1 _386_ (.A(net141),
    .B(_105_),
    .C(_108_),
    .D(_111_),
    .Y(_112_));
 sky130_fd_sc_hd__mux2i_1 _387_ (.A0(net3),
    .A1(net2),
    .S(net95),
    .Y(_113_));
 sky130_fd_sc_hd__nand3b_1 _388_ (.A_N(net95),
    .B(net1),
    .C(net141),
    .Y(_114_));
 sky130_fd_sc_hd__o21a_1 _389_ (.A1(net141),
    .A2(_113_),
    .B1(_114_),
    .X(_115_));
 sky130_fd_sc_hd__mux4_2 _390_ (.A0(net7),
    .A1(net6),
    .A2(net5),
    .A3(net98),
    .S0(net95),
    .S1(net141),
    .X(_116_));
 sky130_fd_sc_hd__nor2_1 _391_ (.A(net138),
    .B(_116_),
    .Y(_117_));
 sky130_fd_sc_hd__nor2_1 _392_ (.A(net13),
    .B(net14),
    .Y(_118_));
 sky130_fd_sc_hd__and4bb_2 _393_ (.A_N(net20),
    .B_N(net17),
    .C(net120),
    .D(net19),
    .X(_119_));
 sky130_fd_sc_hd__nand2_1 _394_ (.A(_118_),
    .B(_119_),
    .Y(_120_));
 sky130_fd_sc_hd__a2111oi_0 _395_ (.A1(net138),
    .A2(_115_),
    .B1(_117_),
    .C1(_120_),
    .D1(net132),
    .Y(_121_));
 sky130_fd_sc_hd__nor4_1 _396_ (.A(_089_),
    .B(_103_),
    .C(_112_),
    .D(_121_),
    .Y(_122_));
 sky130_fd_sc_hd__inv_2 _397_ (.A(_011_),
    .Y(_123_));
 sky130_fd_sc_hd__nor2b_1 _398_ (.A(net120),
    .B_N(net129),
    .Y(_124_));
 sky130_fd_sc_hd__nand2_1 _399_ (.A(_097_),
    .B(_124_),
    .Y(_125_));
 sky130_fd_sc_hd__inv_2 _400_ (.A(_043_),
    .Y(_126_));
 sky130_fd_sc_hd__o21bai_1 _401_ (.A1(_053_),
    .A2(_005_),
    .B1_N(_054_),
    .Y(_127_));
 sky130_fd_sc_hd__and2b_1 _402_ (.A_N(_043_),
    .B(_020_),
    .X(_128_));
 sky130_fd_sc_hd__a311oi_1 _403_ (.A1(_126_),
    .A2(_021_),
    .A3(_127_),
    .B1(_128_),
    .C1(_044_),
    .Y(_129_));
 sky130_fd_sc_hd__or4_1 _404_ (.A(_014_),
    .B(_123_),
    .C(_125_),
    .D(_129_),
    .X(_130_));
 sky130_fd_sc_hd__nand4b_1 _405_ (.A_N(_010_),
    .B(_092_),
    .C(_129_),
    .D(_014_),
    .Y(_131_));
 sky130_fd_sc_hd__o31a_1 _406_ (.A1(net118),
    .A2(net125),
    .A3(net120),
    .B1(net111),
    .X(_132_));
 sky130_fd_sc_hd__or3_1 _407_ (.A(_068_),
    .B(net21),
    .C(_132_),
    .X(_133_));
 sky130_fd_sc_hd__a31oi_1 _408_ (.A1(_122_),
    .A2(_130_),
    .A3(_131_),
    .B1(_133_),
    .Y(_134_));
 sky130_fd_sc_hd__a221o_1 _409_ (.A1(net29),
    .A2(_067_),
    .B1(_075_),
    .B2(_082_),
    .C1(_134_),
    .X(_056_));
 sky130_fd_sc_hd__mux2i_1 _410_ (.A0(net6),
    .A1(net5),
    .S(net95),
    .Y(_135_));
 sky130_fd_sc_hd__mux2_2 _411_ (.A0(net98),
    .A1(net3),
    .S(net95),
    .X(_136_));
 sky130_fd_sc_hd__nor2_1 _412_ (.A(_007_),
    .B(_136_),
    .Y(_137_));
 sky130_fd_sc_hd__nand2_1 _413_ (.A(_086_),
    .B(_119_),
    .Y(_138_));
 sky130_fd_sc_hd__a2111oi_0 _414_ (.A1(_007_),
    .A2(_135_),
    .B1(_137_),
    .C1(_105_),
    .D1(_138_),
    .Y(_139_));
 sky130_fd_sc_hd__nor3_1 _416_ (.A(net95),
    .B(net13),
    .C(net14),
    .Y(_141_));
 sky130_fd_sc_hd__mux2_2 _417_ (.A0(net6),
    .A1(net7),
    .S(net95),
    .X(_142_));
 sky130_fd_sc_hd__nor3_1 _418_ (.A(net141),
    .B(net13),
    .C(net14),
    .Y(_143_));
 sky130_fd_sc_hd__a32o_1 _419_ (.A1(net141),
    .A2(net96),
    .A3(_141_),
    .B1(_142_),
    .B2(_143_),
    .X(_144_));
 sky130_fd_sc_hd__nor2b_1 _420_ (.A(_111_),
    .B_N(_144_),
    .Y(_145_));
 sky130_fd_sc_hd__mux2i_1 _421_ (.A0(net96),
    .A1(_142_),
    .S(_143_),
    .Y(_146_));
 sky130_fd_sc_hd__nor3b_1 _422_ (.A(net122),
    .B(net120),
    .C_N(net114),
    .Y(_147_));
 sky130_fd_sc_hd__nand3b_1 _423_ (.A_N(net114),
    .B(net122),
    .C(net120),
    .Y(_148_));
 sky130_fd_sc_hd__nor2_1 _424_ (.A(_016_),
    .B(_148_),
    .Y(_149_));
 sky130_fd_sc_hd__a21oi_1 _425_ (.A1(_017_),
    .A2(_147_),
    .B1(_149_),
    .Y(_150_));
 sky130_fd_sc_hd__o22ai_1 _427_ (.A1(_088_),
    .A2(_146_),
    .B1(_150_),
    .B2(net105),
    .Y(_152_));
 sky130_fd_sc_hd__clkinv_1 _428_ (.A(net28),
    .Y(_153_));
 sky130_fd_sc_hd__inv_2 _429_ (.A(net11),
    .Y(_051_));
 sky130_fd_sc_hd__nor2_1 _430_ (.A(net131),
    .B(_051_),
    .Y(_154_));
 sky130_fd_sc_hd__mux2_2 _431_ (.A0(net2),
    .A1(net1),
    .S(net95),
    .X(_155_));
 sky130_fd_sc_hd__nand4_1 _432_ (.A(_143_),
    .B(_119_),
    .C(_154_),
    .D(_155_),
    .Y(_156_));
 sky130_fd_sc_hd__and2b_1 _433_ (.A_N(net119),
    .B(net120),
    .X(_157_));
 sky130_fd_sc_hd__nand3_1 _434_ (.A(_018_),
    .B(_099_),
    .C(_157_),
    .Y(_158_));
 sky130_fd_sc_hd__o2111ai_1 _435_ (.A1(net104),
    .A2(_153_),
    .B1(_102_),
    .C1(_156_),
    .D1(_158_),
    .Y(_159_));
 sky130_fd_sc_hd__nor4_1 _436_ (.A(_139_),
    .B(_145_),
    .C(_152_),
    .D(_159_),
    .Y(_160_));
 sky130_fd_sc_hd__a21oi_1 _437_ (.A1(_008_),
    .A2(_000_),
    .B1(_036_),
    .Y(_161_));
 sky130_fd_sc_hd__nand3_1 _438_ (.A(_053_),
    .B(_043_),
    .C(_028_),
    .Y(_162_));
 sky130_fd_sc_hd__o22ai_1 _439_ (.A1(_126_),
    .A2(_078_),
    .B1(_161_),
    .B2(_162_),
    .Y(_163_));
 sky130_fd_sc_hd__nor2_1 _440_ (.A(_045_),
    .B(_163_),
    .Y(_164_));
 sky130_fd_sc_hd__xnor2_1 _441_ (.A(_017_),
    .B(_164_),
    .Y(_165_));
 sky130_fd_sc_hd__o21bai_1 _442_ (.A1(_008_),
    .A2(_004_),
    .B1_N(_035_),
    .Y(_166_));
 sky130_fd_sc_hd__nor3b_1 _443_ (.A(_053_),
    .B(_043_),
    .C_N(_021_),
    .Y(_167_));
 sky130_fd_sc_hd__and3b_1 _444_ (.A_N(_043_),
    .B(_021_),
    .C(_054_),
    .X(_168_));
 sky130_fd_sc_hd__a2111oi_0 _445_ (.A1(_166_),
    .A2(_167_),
    .B1(_168_),
    .C1(_128_),
    .D1(_044_),
    .Y(_169_));
 sky130_fd_sc_hd__xnor2_1 _446_ (.A(_011_),
    .B(_169_),
    .Y(_170_));
 sky130_fd_sc_hd__a22oi_1 _447_ (.A1(_074_),
    .A2(_165_),
    .B1(_170_),
    .B2(_092_),
    .Y(_171_));
 sky130_fd_sc_hd__and2_1 _448_ (.A(net104),
    .B(_132_),
    .X(_172_));
 sky130_fd_sc_hd__nor2_1 _449_ (.A(net21),
    .B(_172_),
    .Y(_173_));
 sky130_fd_sc_hd__o21ai_0 _450_ (.A1(net103),
    .A2(net28),
    .B1(_173_),
    .Y(_174_));
 sky130_fd_sc_hd__a21oi_1 _451_ (.A1(_160_),
    .A2(_171_),
    .B1(_174_),
    .Y(_057_));
 sky130_fd_sc_hd__nor2_1 _452_ (.A(_042_),
    .B(_148_),
    .Y(_175_));
 sky130_fd_sc_hd__a21oi_1 _453_ (.A1(_043_),
    .A2(_147_),
    .B1(_175_),
    .Y(_176_));
 sky130_fd_sc_hd__a21oi_1 _455_ (.A1(_021_),
    .A2(_127_),
    .B1(_020_),
    .Y(_178_));
 sky130_fd_sc_hd__a21oi_1 _456_ (.A1(_077_),
    .A2(_078_),
    .B1(net124),
    .Y(_179_));
 sky130_fd_sc_hd__a21oi_1 _457_ (.A1(net124),
    .A2(_178_),
    .B1(_179_),
    .Y(_180_));
 sky130_fd_sc_hd__xnor2_1 _458_ (.A(_126_),
    .B(_180_),
    .Y(_181_));
 sky130_fd_sc_hd__or3_1 _459_ (.A(net117),
    .B(net110),
    .C(net120),
    .X(_182_));
 sky130_fd_sc_hd__nand3_1 _460_ (.A(_045_),
    .B(_099_),
    .C(_157_),
    .Y(_183_));
 sky130_fd_sc_hd__nand2_1 _461_ (.A(_102_),
    .B(_183_),
    .Y(_184_));
 sky130_fd_sc_hd__nand3_1 _462_ (.A(net1),
    .B(net94),
    .C(_119_),
    .Y(_185_));
 sky130_fd_sc_hd__nor3_1 _463_ (.A(net131),
    .B(_051_),
    .C(_185_),
    .Y(_186_));
 sky130_fd_sc_hd__a211oi_1 _464_ (.A1(_068_),
    .A2(net27),
    .B1(_184_),
    .C1(_186_),
    .Y(_187_));
 sky130_fd_sc_hd__o221ai_1 _465_ (.A1(net110),
    .A2(_176_),
    .B1(_181_),
    .B2(_182_),
    .C1(_187_),
    .Y(_188_));
 sky130_fd_sc_hd__a21oi_1 _466_ (.A1(_118_),
    .A2(_109_),
    .B1(net93),
    .Y(_189_));
 sky130_fd_sc_hd__nor2_1 _467_ (.A(net96),
    .B(_141_),
    .Y(_190_));
 sky130_fd_sc_hd__a2111oi_0 _468_ (.A1(_022_),
    .A2(_141_),
    .B1(_189_),
    .C1(_190_),
    .D1(_007_),
    .Y(_191_));
 sky130_fd_sc_hd__mux2_2 _469_ (.A0(net5),
    .A1(net6),
    .S(net95),
    .X(_192_));
 sky130_fd_sc_hd__o211ai_1 _470_ (.A1(net93),
    .A2(_109_),
    .B1(_192_),
    .C1(_118_),
    .Y(_193_));
 sky130_fd_sc_hd__nand3_1 _471_ (.A(net96),
    .B(_105_),
    .C(net93),
    .Y(_194_));
 sky130_fd_sc_hd__a21oi_1 _472_ (.A1(_193_),
    .A2(_194_),
    .B1(net141),
    .Y(_195_));
 sky130_fd_sc_hd__nor2_1 _473_ (.A(_191_),
    .B(_195_),
    .Y(_196_));
 sky130_fd_sc_hd__nand2_1 _474_ (.A(net95),
    .B(net98),
    .Y(_197_));
 sky130_fd_sc_hd__o211a_1 _475_ (.A1(_040_),
    .A2(net95),
    .B1(_197_),
    .C1(_007_),
    .X(_198_));
 sky130_fd_sc_hd__a211o_1 _476_ (.A1(net141),
    .A2(_113_),
    .B1(_120_),
    .C1(_198_),
    .X(_199_));
 sky130_fd_sc_hd__a21boi_0 _477_ (.A1(_196_),
    .A2(_199_),
    .B1_N(_086_),
    .Y(_200_));
 sky130_fd_sc_hd__o221a_1 _478_ (.A1(net103),
    .A2(net27),
    .B1(_188_),
    .B2(_200_),
    .C1(_173_),
    .X(_058_));
 sky130_fd_sc_hd__inv_2 _479_ (.A(_053_),
    .Y(_201_));
 sky130_fd_sc_hd__o21bai_1 _480_ (.A1(_201_),
    .A2(_161_),
    .B1_N(_055_),
    .Y(_202_));
 sky130_fd_sc_hd__xor2_1 _481_ (.A(_028_),
    .B(_202_),
    .X(_203_));
 sky130_fd_sc_hd__nand2_1 _482_ (.A(_074_),
    .B(_203_),
    .Y(_204_));
 sky130_fd_sc_hd__mux2i_1 _483_ (.A0(net97),
    .A1(net5),
    .S(net95),
    .Y(_205_));
 sky130_fd_sc_hd__nor2_1 _484_ (.A(net141),
    .B(_205_),
    .Y(_206_));
 sky130_fd_sc_hd__a21oi_1 _485_ (.A1(net141),
    .A2(_142_),
    .B1(_206_),
    .Y(_207_));
 sky130_fd_sc_hd__mux2i_1 _486_ (.A0(_136_),
    .A1(_155_),
    .S(net141),
    .Y(_208_));
 sky130_fd_sc_hd__o22ai_1 _487_ (.A1(_111_),
    .A2(_207_),
    .B1(_208_),
    .B2(_138_),
    .Y(_209_));
 sky130_fd_sc_hd__nor2_1 _489_ (.A(net137),
    .B(_105_),
    .Y(_211_));
 sky130_fd_sc_hd__nor2_1 _490_ (.A(net96),
    .B(_211_),
    .Y(_212_));
 sky130_fd_sc_hd__nand2_1 _491_ (.A(_019_),
    .B(net93),
    .Y(_213_));
 sky130_fd_sc_hd__a211oi_1 _492_ (.A1(_207_),
    .A2(_211_),
    .B1(_212_),
    .C1(_213_),
    .Y(_214_));
 sky130_fd_sc_hd__a21oi_1 _493_ (.A1(_118_),
    .A2(_209_),
    .B1(_214_),
    .Y(_215_));
 sky130_fd_sc_hd__a21oi_1 _494_ (.A1(_201_),
    .A2(_166_),
    .B1(_054_),
    .Y(_216_));
 sky130_fd_sc_hd__xnor2_1 _495_ (.A(_021_),
    .B(_216_),
    .Y(_217_));
 sky130_fd_sc_hd__nand3_1 _496_ (.A(net96),
    .B(net132),
    .C(net93),
    .Y(_218_));
 sky130_fd_sc_hd__a22o_1 _497_ (.A1(_028_),
    .A2(_100_),
    .B1(_157_),
    .B2(_029_),
    .X(_219_));
 sky130_fd_sc_hd__and4b_1 _498_ (.A_N(_027_),
    .B(net124),
    .C(net120),
    .D(_097_),
    .X(_220_));
 sky130_fd_sc_hd__a221oi_1 _499_ (.A1(_068_),
    .A2(net26),
    .B1(_099_),
    .B2(_219_),
    .C1(_220_),
    .Y(_221_));
 sky130_fd_sc_hd__and2_1 _500_ (.A(_019_),
    .B(_109_),
    .X(_222_));
 sky130_fd_sc_hd__nand4_1 _501_ (.A(net96),
    .B(net135),
    .C(net94),
    .D(_222_),
    .Y(_223_));
 sky130_fd_sc_hd__nand3_1 _502_ (.A(_218_),
    .B(_221_),
    .C(_223_),
    .Y(_224_));
 sky130_fd_sc_hd__a21oi_1 _503_ (.A1(_092_),
    .A2(_217_),
    .B1(_224_),
    .Y(_225_));
 sky130_fd_sc_hd__o21ai_0 _504_ (.A1(net103),
    .A2(net26),
    .B1(_173_),
    .Y(_226_));
 sky130_fd_sc_hd__a31oi_1 _505_ (.A1(_204_),
    .A2(_215_),
    .A3(_225_),
    .B1(_226_),
    .Y(_059_));
 sky130_fd_sc_hd__mux2i_1 _506_ (.A0(net3),
    .A1(net97),
    .S(net95),
    .Y(_227_));
 sky130_fd_sc_hd__nor2_1 _507_ (.A(net141),
    .B(_227_),
    .Y(_228_));
 sky130_fd_sc_hd__a21oi_1 _508_ (.A1(net141),
    .A2(_192_),
    .B1(_228_),
    .Y(_229_));
 sky130_fd_sc_hd__nand2_1 _509_ (.A(net96),
    .B(_105_),
    .Y(_230_));
 sky130_fd_sc_hd__o21ai_0 _510_ (.A1(_105_),
    .A2(_229_),
    .B1(_230_),
    .Y(_231_));
 sky130_fd_sc_hd__a21oi_1 _511_ (.A1(net136),
    .A2(_085_),
    .B1(_213_),
    .Y(_232_));
 sky130_fd_sc_hd__o21ai_0 _512_ (.A1(net137),
    .A2(_231_),
    .B1(_232_),
    .Y(_233_));
 sky130_fd_sc_hd__nor3_1 _513_ (.A(_051_),
    .B(_105_),
    .C(_108_),
    .Y(_234_));
 sky130_fd_sc_hd__nor3_1 _514_ (.A(net137),
    .B(_105_),
    .C(_227_),
    .Y(_235_));
 sky130_fd_sc_hd__nand2_1 _515_ (.A(_192_),
    .B(_211_),
    .Y(_236_));
 sky130_fd_sc_hd__a21boi_0 _516_ (.A1(net141),
    .A2(_236_),
    .B1_N(_222_),
    .Y(_237_));
 sky130_fd_sc_hd__o31ai_1 _517_ (.A1(net141),
    .A2(_234_),
    .A3(_235_),
    .B1(_237_),
    .Y(_238_));
 sky130_fd_sc_hd__nor3_1 _518_ (.A(_105_),
    .B(_115_),
    .C(_138_),
    .Y(_239_));
 sky130_fd_sc_hd__nand2b_1 _519_ (.A_N(net119),
    .B(net127),
    .Y(_240_));
 sky130_fd_sc_hd__nand2b_1 _520_ (.A_N(net129),
    .B(net118),
    .Y(_241_));
 sky130_fd_sc_hd__o21ai_0 _521_ (.A1(_005_),
    .A2(_240_),
    .B1(_241_),
    .Y(_242_));
 sky130_fd_sc_hd__nor3b_1 _522_ (.A(_240_),
    .B(_053_),
    .C_N(_005_),
    .Y(_243_));
 sky130_fd_sc_hd__a21oi_1 _523_ (.A1(_053_),
    .A2(_242_),
    .B1(_243_),
    .Y(_244_));
 sky130_fd_sc_hd__nor3_1 _524_ (.A(net109),
    .B(net120),
    .C(_244_),
    .Y(_245_));
 sky130_fd_sc_hd__nand2_1 _525_ (.A(_068_),
    .B(net25),
    .Y(_246_));
 sky130_fd_sc_hd__nor2_1 _526_ (.A(_055_),
    .B(net126),
    .Y(_247_));
 sky130_fd_sc_hd__a21oi_1 _527_ (.A1(net126),
    .A2(_052_),
    .B1(_247_),
    .Y(_248_));
 sky130_fd_sc_hd__xor2_1 _528_ (.A(_053_),
    .B(_001_),
    .X(_249_));
 sky130_fd_sc_hd__a32oi_1 _529_ (.A1(net120),
    .A2(_097_),
    .A3(_248_),
    .B1(_249_),
    .B2(_074_),
    .Y(_250_));
 sky130_fd_sc_hd__nand3_1 _530_ (.A(_218_),
    .B(_246_),
    .C(_250_),
    .Y(_251_));
 sky130_fd_sc_hd__nor3_1 _531_ (.A(_239_),
    .B(_245_),
    .C(_251_),
    .Y(_252_));
 sky130_fd_sc_hd__nor2_1 _532_ (.A(net102),
    .B(net25),
    .Y(_253_));
 sky130_fd_sc_hd__or3_1 _533_ (.A(net21),
    .B(_172_),
    .C(_253_),
    .X(_254_));
 sky130_fd_sc_hd__a31oi_1 _534_ (.A1(_233_),
    .A2(_238_),
    .A3(_252_),
    .B1(_254_),
    .Y(_060_));
 sky130_fd_sc_hd__o21ai_0 _535_ (.A1(_007_),
    .A2(_051_),
    .B1(_118_),
    .Y(_255_));
 sky130_fd_sc_hd__a32oi_1 _536_ (.A1(net137),
    .A2(_143_),
    .A3(_142_),
    .B1(_255_),
    .B2(net96),
    .Y(_256_));
 sky130_fd_sc_hd__nand2_1 _537_ (.A(net141),
    .B(_205_),
    .Y(_257_));
 sky130_fd_sc_hd__nand2_1 _538_ (.A(net3),
    .B(net95),
    .Y(_258_));
 sky130_fd_sc_hd__o211ai_1 _539_ (.A1(net95),
    .A2(_003_),
    .B1(_258_),
    .C1(_007_),
    .Y(_259_));
 sky130_fd_sc_hd__nand3_1 _540_ (.A(_118_),
    .B(_257_),
    .C(_259_),
    .Y(_260_));
 sky130_fd_sc_hd__o21ai_0 _541_ (.A1(_213_),
    .A2(_256_),
    .B1(_260_),
    .Y(_261_));
 sky130_fd_sc_hd__a21o_1 _542_ (.A1(net137),
    .A2(_146_),
    .B1(_213_),
    .X(_262_));
 sky130_fd_sc_hd__nand2_1 _543_ (.A(_111_),
    .B(_262_),
    .Y(_263_));
 sky130_fd_sc_hd__nor2_1 _544_ (.A(net111),
    .B(net120),
    .Y(_264_));
 sky130_fd_sc_hd__clkinv_1 _545_ (.A(_008_),
    .Y(_265_));
 sky130_fd_sc_hd__o22ai_1 _546_ (.A1(_265_),
    .A2(_241_),
    .B1(_240_),
    .B2(_006_),
    .Y(_266_));
 sky130_fd_sc_hd__a21boi_0 _547_ (.A1(_264_),
    .A2(_266_),
    .B1_N(_218_),
    .Y(_267_));
 sky130_fd_sc_hd__nand4_1 _548_ (.A(_143_),
    .B(_086_),
    .C(_119_),
    .D(_155_),
    .Y(_268_));
 sky130_fd_sc_hd__nand2_1 _549_ (.A(net126),
    .B(net120),
    .Y(_269_));
 sky130_fd_sc_hd__mux2i_1 _550_ (.A0(_002_),
    .A1(_036_),
    .S(net120),
    .Y(_270_));
 sky130_fd_sc_hd__o22ai_1 _551_ (.A1(_034_),
    .A2(_269_),
    .B1(_270_),
    .B2(net126),
    .Y(_271_));
 sky130_fd_sc_hd__a32oi_1 _552_ (.A1(net137),
    .A2(_144_),
    .A3(_222_),
    .B1(_271_),
    .B2(_097_),
    .Y(_272_));
 sky130_fd_sc_hd__nand3_1 _553_ (.A(_267_),
    .B(_268_),
    .C(_272_),
    .Y(_273_));
 sky130_fd_sc_hd__a21oi_1 _554_ (.A1(_261_),
    .A2(_263_),
    .B1(_273_),
    .Y(_274_));
 sky130_fd_sc_hd__nand2_1 _555_ (.A(net24),
    .B(_067_),
    .Y(_275_));
 sky130_fd_sc_hd__o21ai_0 _556_ (.A1(_133_),
    .A2(_274_),
    .B1(_275_),
    .Y(_061_));
 sky130_fd_sc_hd__and3b_1 _557_ (.A_N(net112),
    .B(_124_),
    .C(net116),
    .X(_276_));
 sky130_fd_sc_hd__nor3b_1 _558_ (.A(_038_),
    .B(_013_),
    .C_N(_039_),
    .Y(_277_));
 sky130_fd_sc_hd__nor2_1 _559_ (.A(_123_),
    .B(_129_),
    .Y(_278_));
 sky130_fd_sc_hd__o21ai_0 _560_ (.A1(_010_),
    .A2(_278_),
    .B1(_014_),
    .Y(_279_));
 sky130_fd_sc_hd__nor2_1 _561_ (.A(_000_),
    .B(net128),
    .Y(_280_));
 sky130_fd_sc_hd__a21oi_1 _562_ (.A1(net128),
    .A2(_032_),
    .B1(_280_),
    .Y(_281_));
 sky130_fd_sc_hd__nor2b_1 _563_ (.A(net120),
    .B_N(_033_),
    .Y(_282_));
 sky130_fd_sc_hd__a21oi_1 _564_ (.A1(net120),
    .A2(_281_),
    .B1(_282_),
    .Y(_283_));
 sky130_fd_sc_hd__nor2b_1 _565_ (.A(_039_),
    .B_N(_038_),
    .Y(_284_));
 sky130_fd_sc_hd__a222oi_1 _566_ (.A1(_068_),
    .A2(net23),
    .B1(_099_),
    .B2(_282_),
    .C1(_284_),
    .C2(_276_),
    .Y(_285_));
 sky130_fd_sc_hd__o311ai_0 _567_ (.A1(net119),
    .A2(net108),
    .A3(_283_),
    .B1(_285_),
    .C1(_218_),
    .Y(_286_));
 sky130_fd_sc_hd__a31oi_1 _568_ (.A1(_276_),
    .A2(_277_),
    .A3(_279_),
    .B1(_286_),
    .Y(_287_));
 sky130_fd_sc_hd__mux4_2 _569_ (.A0(net1),
    .A1(net2),
    .A2(net3),
    .A3(net97),
    .S0(net95),
    .S1(net141),
    .X(_288_));
 sky130_fd_sc_hd__o211ai_1 _570_ (.A1(net93),
    .A2(_109_),
    .B1(_288_),
    .C1(_118_),
    .Y(_289_));
 sky130_fd_sc_hd__nand3_1 _571_ (.A(_185_),
    .B(_194_),
    .C(_289_),
    .Y(_290_));
 sky130_fd_sc_hd__nor2_1 _572_ (.A(net135),
    .B(_290_),
    .Y(_291_));
 sky130_fd_sc_hd__a211o_1 _573_ (.A1(net135),
    .A2(_196_),
    .B1(_291_),
    .C1(net130),
    .X(_292_));
 sky130_fd_sc_hd__o21ai_0 _574_ (.A1(net101),
    .A2(net23),
    .B1(_173_),
    .Y(_293_));
 sky130_fd_sc_hd__a21oi_1 _575_ (.A1(_287_),
    .A2(_292_),
    .B1(_293_),
    .Y(_062_));
 sky130_fd_sc_hd__inv_2 _576_ (.A(net1),
    .Y(_030_));
 sky130_fd_sc_hd__inv_2 _577_ (.A(net13),
    .Y(_041_));
 sky130_fd_sc_hd__inv_2 _578_ (.A(net95),
    .Y(_031_));
 sky130_fd_sc_hd__inv_2 _579_ (.A(net96),
    .Y(_046_));
 sky130_fd_sc_hd__nor2_1 _580_ (.A(_133_),
    .B(_125_),
    .Y(_294_));
 sky130_fd_sc_hd__o21bai_1 _581_ (.A1(_123_),
    .A2(_169_),
    .B1_N(_010_),
    .Y(_295_));
 sky130_fd_sc_hd__a21oi_1 _582_ (.A1(_014_),
    .A2(_295_),
    .B1(_013_),
    .Y(_296_));
 sky130_fd_sc_hd__xnor2_1 _583_ (.A(_039_),
    .B(_296_),
    .Y(_297_));
 sky130_fd_sc_hd__o21ai_0 _584_ (.A1(_017_),
    .A2(_018_),
    .B1(_024_),
    .Y(_298_));
 sky130_fd_sc_hd__nor3_1 _585_ (.A(_045_),
    .B(_018_),
    .C(_163_),
    .Y(_299_));
 sky130_fd_sc_hd__o21bai_1 _586_ (.A1(_298_),
    .A2(_299_),
    .B1_N(_025_),
    .Y(_300_));
 sky130_fd_sc_hd__xor2_1 _587_ (.A(_048_),
    .B(_300_),
    .X(_301_));
 sky130_fd_sc_hd__nand3b_1 _588_ (.A_N(net106),
    .B(net120),
    .C(_049_),
    .Y(_302_));
 sky130_fd_sc_hd__nand3b_1 _589_ (.A_N(net120),
    .B(net96),
    .C(net106),
    .Y(_303_));
 sky130_fd_sc_hd__a211oi_1 _590_ (.A1(_302_),
    .A2(_303_),
    .B1(net113),
    .C1(net121),
    .Y(_304_));
 sky130_fd_sc_hd__a2bb2oi_1 _591_ (.A1_N(_047_),
    .A2_N(_148_),
    .B1(_147_),
    .B2(_048_),
    .Y(_305_));
 sky130_fd_sc_hd__nand4_1 _592_ (.A(net96),
    .B(net94),
    .C(_086_),
    .D(_109_),
    .Y(_306_));
 sky130_fd_sc_hd__o21ai_0 _593_ (.A1(net106),
    .A2(_305_),
    .B1(_306_),
    .Y(_307_));
 sky130_fd_sc_hd__mux4_2 _594_ (.A0(net96),
    .A1(net6),
    .A2(net7),
    .A3(net5),
    .S0(net141),
    .S1(net95),
    .X(_308_));
 sky130_fd_sc_hd__nor2_1 _595_ (.A(net138),
    .B(_308_),
    .Y(_309_));
 sky130_fd_sc_hd__a2111oi_0 _596_ (.A1(net138),
    .A2(_208_),
    .B1(_309_),
    .C1(_120_),
    .D1(net132),
    .Y(_310_));
 sky130_fd_sc_hd__nor3_1 _597_ (.A(_304_),
    .B(_307_),
    .C(_310_),
    .Y(_311_));
 sky130_fd_sc_hd__nand2_1 _598_ (.A(net30),
    .B(_067_),
    .Y(_312_));
 sky130_fd_sc_hd__o21ai_0 _599_ (.A1(_133_),
    .A2(_311_),
    .B1(_312_),
    .Y(_313_));
 sky130_fd_sc_hd__a221o_1 _600_ (.A1(_294_),
    .A2(_297_),
    .B1(_301_),
    .B2(_075_),
    .C1(_313_),
    .X(_063_));
 sky130_fd_sc_hd__inv_2 _601_ (.A(net6),
    .Y(_015_));
 sky130_fd_sc_hd__fa_1 _602_ (.A(net2),
    .B(net141),
    .CIN(_000_),
    .COUT(_001_),
    .SUM(_002_));
 sky130_fd_sc_hd__fa_1 _603_ (.A(_003_),
    .B(net141),
    .CIN(_004_),
    .COUT(_005_),
    .SUM(_006_));
 sky130_fd_sc_hd__ha_1 _604_ (.A(net6),
    .B(_009_),
    .COUT(_010_),
    .SUM(_011_));
 sky130_fd_sc_hd__ha_1 _605_ (.A(net7),
    .B(_012_),
    .COUT(_013_),
    .SUM(_014_));
 sky130_fd_sc_hd__ha_1 _606_ (.A(_015_),
    .B(_009_),
    .COUT(_016_),
    .SUM(_017_));
 sky130_fd_sc_hd__ha_1 _607_ (.A(net6),
    .B(net14),
    .COUT(_018_),
    .SUM(_315_));
 sky130_fd_sc_hd__ha_1 _608_ (.A(net4),
    .B(_019_),
    .COUT(_020_),
    .SUM(_021_));
 sky130_fd_sc_hd__ha_1 _609_ (.A(_022_),
    .B(_012_),
    .COUT(_023_),
    .SUM(_024_));
 sky130_fd_sc_hd__ha_1 _610_ (.A(net7),
    .B(net15),
    .COUT(_025_),
    .SUM(_316_));
 sky130_fd_sc_hd__ha_1 _611_ (.A(_026_),
    .B(_019_),
    .COUT(_027_),
    .SUM(_028_));
 sky130_fd_sc_hd__ha_1 _612_ (.A(net99),
    .B(net133),
    .COUT(_029_),
    .SUM(_317_));
 sky130_fd_sc_hd__ha_1 _613_ (.A(_030_),
    .B(_031_),
    .COUT(_032_),
    .SUM(_033_));
 sky130_fd_sc_hd__ha_1 _614_ (.A(_030_),
    .B(net95),
    .COUT(_004_),
    .SUM(_318_));
 sky130_fd_sc_hd__ha_1 _615_ (.A(net1),
    .B(net95),
    .COUT(_000_),
    .SUM(_319_));
 sky130_fd_sc_hd__ha_1 _616_ (.A(_003_),
    .B(_007_),
    .COUT(_034_),
    .SUM(_008_));
 sky130_fd_sc_hd__ha_1 _617_ (.A(net2),
    .B(_007_),
    .COUT(_035_),
    .SUM(_320_));
 sky130_fd_sc_hd__ha_1 _618_ (.A(net2),
    .B(net141),
    .COUT(_036_),
    .SUM(_321_));
 sky130_fd_sc_hd__ha_1 _619_ (.A(net96),
    .B(_037_),
    .COUT(_038_),
    .SUM(_039_));
 sky130_fd_sc_hd__ha_1 _620_ (.A(_040_),
    .B(_041_),
    .COUT(_042_),
    .SUM(_043_));
 sky130_fd_sc_hd__ha_1 _621_ (.A(net5),
    .B(_041_),
    .COUT(_044_),
    .SUM(_322_));
 sky130_fd_sc_hd__ha_1 _622_ (.A(net5),
    .B(net13),
    .COUT(_045_),
    .SUM(_323_));
 sky130_fd_sc_hd__ha_1 _623_ (.A(_046_),
    .B(_037_),
    .COUT(_047_),
    .SUM(_048_));
 sky130_fd_sc_hd__ha_1 _624_ (.A(net96),
    .B(net16),
    .COUT(_049_),
    .SUM(_324_));
 sky130_fd_sc_hd__ha_1 _625_ (.A(_050_),
    .B(_051_),
    .COUT(_052_),
    .SUM(_053_));
 sky130_fd_sc_hd__ha_1 _626_ (.A(net3),
    .B(_051_),
    .COUT(_054_),
    .SUM(_325_));
 sky130_fd_sc_hd__ha_1 _627_ (.A(net3),
    .B(net139),
    .COUT(_055_),
    .SUM(_326_));
 sky130_fd_sc_hd__clkbuf_8 clkbuf_0_clock (.A(clock),
    .X(clknet_0_clock));
 sky130_fd_sc_hd__clkbuf_8 clkbuf_1_0__f_clock (.A(clknet_0_clock),
    .X(clknet_1_0__leaf_clock));
 sky130_fd_sc_hd__clkbuf_8 clkbuf_1_1__f_clock (.A(clknet_0_clock),
    .X(clknet_1_1__leaf_clock));
 sky130_fd_sc_hd__clkbuf_1 clkload0 (.A(clknet_1_0__leaf_clock));
 sky130_fd_sc_hd__buf_1 input1 (.A(a[0]),
    .X(net1));
 sky130_fd_sc_hd__buf_1 input10 (.A(b[1]),
    .X(net10));
 sky130_fd_sc_hd__buf_1 input11 (.A(b[2]),
    .X(net11));
 sky130_fd_sc_hd__buf_1 input12 (.A(b[3]),
    .X(net12));
 sky130_fd_sc_hd__buf_1 input13 (.A(b[4]),
    .X(net13));
 sky130_fd_sc_hd__buf_1 input14 (.A(b[5]),
    .X(net14));
 sky130_fd_sc_hd__buf_1 input15 (.A(b[6]),
    .X(net15));
 sky130_fd_sc_hd__buf_1 input16 (.A(b[7]),
    .X(net16));
 sky130_fd_sc_hd__buf_1 input17 (.A(op[0]),
    .X(net17));
 sky130_fd_sc_hd__buf_1 input18 (.A(op[1]),
    .X(net18));
 sky130_fd_sc_hd__buf_1 input19 (.A(op[2]),
    .X(net19));
 sky130_fd_sc_hd__buf_1 input2 (.A(a[1]),
    .X(net2));
 sky130_fd_sc_hd__buf_1 input20 (.A(op[3]),
    .X(net20));
 sky130_fd_sc_hd__buf_1 input21 (.A(reset),
    .X(net21));
 sky130_fd_sc_hd__buf_1 input22 (.A(valid),
    .X(net22));
 sky130_fd_sc_hd__buf_1 input3 (.A(a[2]),
    .X(net3));
 sky130_fd_sc_hd__buf_1 input4 (.A(a[3]),
    .X(net4));
 sky130_fd_sc_hd__buf_1 input5 (.A(a[4]),
    .X(net5));
 sky130_fd_sc_hd__buf_1 input6 (.A(a[5]),
    .X(net6));
 sky130_fd_sc_hd__buf_1 input7 (.A(a[6]),
    .X(net7));
 sky130_fd_sc_hd__buf_1 input8 (.A(a[7]),
    .X(net8));
 sky130_fd_sc_hd__buf_1 input9 (.A(b[0]),
    .X(net9));
 sky130_fd_sc_hd__buf_1 output23 (.A(net23),
    .X(result[0]));
 sky130_fd_sc_hd__buf_1 output24 (.A(net24),
    .X(result[1]));
 sky130_fd_sc_hd__buf_1 output25 (.A(net25),
    .X(result[2]));
 sky130_fd_sc_hd__buf_1 output26 (.A(net26),
    .X(result[3]));
 sky130_fd_sc_hd__buf_1 output27 (.A(net27),
    .X(result[4]));
 sky130_fd_sc_hd__buf_1 output28 (.A(net28),
    .X(result[5]));
 sky130_fd_sc_hd__buf_1 output29 (.A(net29),
    .X(result[6]));
 sky130_fd_sc_hd__buf_1 output30 (.A(net30),
    .X(result[7]));
 sky130_fd_sc_hd__buf_1 output31 (.A(net31),
    .X(result_valid));
 sky130_fd_sc_hd__buf_4 place100 (.A(net4),
    .X(net100));
 sky130_fd_sc_hd__buf_4 place101 (.A(net104),
    .X(net101));
 sky130_fd_sc_hd__buf_4 place102 (.A(net104),
    .X(net102));
 sky130_fd_sc_hd__buf_4 place103 (.A(net104),
    .X(net103));
 sky130_fd_sc_hd__buf_4 place104 (.A(net22),
    .X(net104));
 sky130_fd_sc_hd__buf_4 place105 (.A(net106),
    .X(net105));
 sky130_fd_sc_hd__buf_4 place106 (.A(net107),
    .X(net106));
 sky130_fd_sc_hd__buf_4 place107 (.A(net20),
    .X(net107));
 sky130_fd_sc_hd__buf_4 place108 (.A(net111),
    .X(net108));
 sky130_fd_sc_hd__buf_4 place109 (.A(net110),
    .X(net109));
 sky130_fd_sc_hd__buf_4 place110 (.A(net111),
    .X(net110));
 sky130_fd_sc_hd__buf_4 place111 (.A(net112),
    .X(net111));
 sky130_fd_sc_hd__buf_4 place112 (.A(net20),
    .X(net112));
 sky130_fd_sc_hd__buf_4 place113 (.A(net114),
    .X(net113));
 sky130_fd_sc_hd__buf_4 place114 (.A(net115),
    .X(net114));
 sky130_fd_sc_hd__buf_4 place115 (.A(net19),
    .X(net115));
 sky130_fd_sc_hd__buf_4 place116 (.A(net119),
    .X(net116));
 sky130_fd_sc_hd__buf_4 place117 (.A(net118),
    .X(net117));
 sky130_fd_sc_hd__buf_4 place118 (.A(net119),
    .X(net118));
 sky130_fd_sc_hd__buf_4 place119 (.A(net19),
    .X(net119));
 sky130_fd_sc_hd__buf_4 place120 (.A(net18),
    .X(net120));
 sky130_fd_sc_hd__buf_4 place121 (.A(net122),
    .X(net121));
 sky130_fd_sc_hd__buf_4 place122 (.A(net123),
    .X(net122));
 sky130_fd_sc_hd__buf_4 place123 (.A(net17),
    .X(net123));
 sky130_fd_sc_hd__buf_4 place124 (.A(net129),
    .X(net124));
 sky130_fd_sc_hd__buf_4 place125 (.A(net127),
    .X(net125));
 sky130_fd_sc_hd__buf_4 place126 (.A(net127),
    .X(net126));
 sky130_fd_sc_hd__buf_4 place127 (.A(net129),
    .X(net127));
 sky130_fd_sc_hd__buf_4 place128 (.A(net129),
    .X(net128));
 sky130_fd_sc_hd__buf_4 place129 (.A(net17),
    .X(net129));
 sky130_fd_sc_hd__buf_4 place130 (.A(net131),
    .X(net130));
 sky130_fd_sc_hd__buf_4 place131 (.A(net132),
    .X(net131));
 sky130_fd_sc_hd__buf_4 place132 (.A(net133),
    .X(net132));
 sky130_fd_sc_hd__buf_4 place133 (.A(net134),
    .X(net133));
 sky130_fd_sc_hd__buf_4 place134 (.A(net12),
    .X(net134));
 sky130_fd_sc_hd__buf_4 place135 (.A(net137),
    .X(net135));
 sky130_fd_sc_hd__buf_4 place136 (.A(net137),
    .X(net136));
 sky130_fd_sc_hd__buf_4 place137 (.A(net138),
    .X(net137));
 sky130_fd_sc_hd__buf_4 place138 (.A(net139),
    .X(net138));
 sky130_fd_sc_hd__buf_4 place139 (.A(net140),
    .X(net139));
 sky130_fd_sc_hd__buf_4 place140 (.A(net11),
    .X(net140));
 sky130_fd_sc_hd__buf_4 place141 (.A(net10),
    .X(net141));
 sky130_fd_sc_hd__buf_4 place93 (.A(_087_),
    .X(net93));
 sky130_fd_sc_hd__buf_4 place94 (.A(_084_),
    .X(net94));
 sky130_fd_sc_hd__buf_4 place95 (.A(net9),
    .X(net95));
 sky130_fd_sc_hd__buf_4 place96 (.A(net8),
    .X(net96));
 sky130_fd_sc_hd__buf_4 place97 (.A(net98),
    .X(net97));
 sky130_fd_sc_hd__buf_12 place98 (.A(net100),
    .X(net98));
 sky130_fd_sc_hd__buf_4 place99 (.A(net100),
    .X(net99));
 sky130_fd_sc_hd__dfxtp_1 \result[0]$_SDFFE_PP0P_  (.D(_062_),
    .Q(net23),
    .CLK(clknet_1_1__leaf_clock));
 sky130_fd_sc_hd__dfxtp_1 \result[1]$_SDFFE_PP0P_  (.D(_061_),
    .Q(net24),
    .CLK(clknet_1_1__leaf_clock));
 sky130_fd_sc_hd__dfxtp_1 \result[2]$_SDFFE_PP0P_  (.D(_060_),
    .Q(net25),
    .CLK(clknet_1_0__leaf_clock));
 sky130_fd_sc_hd__dfxtp_1 \result[3]$_SDFFE_PP0P_  (.D(_059_),
    .Q(net26),
    .CLK(clknet_1_0__leaf_clock));
 sky130_fd_sc_hd__dfxtp_1 \result[4]$_SDFFE_PP0P_  (.D(_058_),
    .Q(net27),
    .CLK(clknet_1_0__leaf_clock));
 sky130_fd_sc_hd__dfxtp_1 \result[5]$_SDFFE_PP0P_  (.D(_057_),
    .Q(net28),
    .CLK(clknet_1_0__leaf_clock));
 sky130_fd_sc_hd__dfxtp_1 \result[6]$_SDFFE_PP0P_  (.D(_056_),
    .Q(net29),
    .CLK(clknet_1_1__leaf_clock));
 sky130_fd_sc_hd__dfxtp_1 \result[7]$_SDFFE_PP0P_  (.D(_063_),
    .Q(net30),
    .CLK(clknet_1_1__leaf_clock));
 sky130_fd_sc_hd__dfxtp_1 \result_valid$_SDFF_PP0_  (.D(_064_),
    .Q(net31),
    .CLK(clknet_1_1__leaf_clock));
endmodule
