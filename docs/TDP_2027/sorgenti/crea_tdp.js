// TDP RoboCassano27 (RoboCupJunior Rescue Line 2027) on the layout of the official RCJ Rescue TDP template
// (Letter, 0.75" margins, Calibri 11 body, Times New Roman bold headings, Cambria small-caps title).
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Header, Footer, AlignmentType, PageNumber, Table, TableRow,
  TableCell, WidthType, ShadingType, BorderStyle, LevelFormat, VerticalAlign,
} = require("docx");

const D = __dirname;
const OUT = process.argv[2] || path.join(D, "TDP_RoboCassano27_2027.docx");
const FULL = 10080; // text width in DXA (12240 - 2 x 1080)
const PX = 672;     // text width in pixels at 96 dpi
let fig = 0, tab = 0;

// ---------- text helpers ----------
// runs: a string, or an array of strings / {t, b, i, todo}
const R = (x) => (Array.isArray(x) ? x : [x]).map((r) => {
  if (typeof r === "string") return new TextRun({ text: r, font: "Calibri", size: 22 });
  return new TextRun({ text: r.t, bold: !!r.b, italics: !!r.i, font: "Calibri", size: 22,
    highlight: r.todo ? "yellow" : undefined });
});
const P = (x, o = {}) => new Paragraph({ children: R(x), spacing: { after: 100, line: 252 }, alignment: AlignmentType.JUSTIFIED, ...o });
const B = (x, lvl = 0) => new Paragraph({ children: R(x), numbering: { reference: "bul", level: lvl }, spacing: { after: 40, line: 252 } });
const TODO = (t) => ({ t, todo: true });
const H1 = (t) => new Paragraph({ children: [new TextRun({ text: t, font: "Times New Roman", bold: true, size: 24 })],
  spacing: { before: 240, after: 80 }, keepNext: true });
const H2 = (t) => new Paragraph({ children: [new TextRun({ text: t, font: "Times New Roman", bold: true, size: 24 })],
  indent: { left: 270 }, spacing: { before: 140, after: 60 }, keepNext: true });
const HBIG = (t) => new Paragraph({ children: [new TextRun({ text: t, font: "Times New Roman", bold: true, size: 36 })],
  spacing: { before: 280, after: 80 }, keepNext: true });

// ---------- figures ----------
const dims = (f) => {
  const b = fs.readFileSync(f);
  if (f.endsWith(".png")) return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
  let i = 2;  // jpeg: find SOF0/SOF2
  while (i < b.length) {
    if (b[i] !== 0xff) { i++; continue; }
    const m = b[i + 1], len = b.readUInt16BE(i + 2);
    if (m === 0xc0 || m === 0xc2) return { h: b.readUInt16BE(i + 5), w: b.readUInt16BE(i + 7) };
    i += 2 + len;
  }
  throw new Error("size? " + f);
};
const img = (file, widthPx) => {
  const f = path.join(D, file), d = dims(f);
  return new ImageRun({ type: file.endsWith(".png") ? "png" : "jpg", data: fs.readFileSync(f),
    transformation: { width: Math.round(widthPx), height: Math.round(widthPx * d.h / d.w) } });
};
const caption = (text) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 40, after: 160 },
  children: [new TextRun({ text, italics: true, font: "Calibri", size: 20 })] });
const FIG = (file, widthPx, text) => {
  fig += 1;
  return [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 80, after: 0 }, children: [img(file, widthPx)] }),
    caption(`Figure ${fig}: ${text}`)];
};
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const FIGROW = (items, text) => {   // several images side by side, one caption
  fig += 1;
  const w = Math.floor(FULL / items.length);
  const cells = items.map(([file, px]) => new TableCell({ width: { size: w, type: WidthType.DXA },
    borders: { top: none, bottom: none, left: none, right: none }, verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [img(file, px)] })] }));
  return [new Table({ width: { size: w * items.length, type: WidthType.DXA }, columnWidths: items.map(() => w),
    rows: [new TableRow({ children: cells })] }), caption(`Figure ${fig}: ${text}`)];
};

// ---------- tables ----------
const line = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
const TABLE = (title, widths, head, rows) => {
  tab += 1;
  const cell = (x, w, isHead) => new TableCell({ width: { size: w, type: WidthType.DXA },
    borders: { top: line, bottom: line, left: line, right: line },
    shading: isHead ? { fill: "D9E2F3", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    children: [new Paragraph({ spacing: { after: 0 }, children: (Array.isArray(x) ? x : [x]).map((r) =>
      typeof r === "string" ? new TextRun({ text: r, bold: isHead, font: "Calibri", size: 19 })
        : new TextRun({ text: r.t, bold: isHead || !!r.b, font: "Calibri", size: 19, highlight: r.todo ? "yellow" : undefined })) })] });
  return [new Paragraph({ keepNext: true, spacing: { before: 120, after: 60 },
    children: [new TextRun({ text: `Table ${tab}: ${title}`, italics: true, font: "Calibri", size: 20 })] }),
    new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
      rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, widths.at(i), true)) }),
        ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, widths.at(i), false)) }))] }),
    new Paragraph({ spacing: { after: 60 }, children: [] })];
};

// ---------- content ----------
const body = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 },
    children: [new TextRun({ text: "RoboCupJunior Rescue Line 2027", font: "Cambria", size: 36, smallCaps: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
    children: [new TextRun({ text: "Team Description Paper", font: "Cambria", size: 36, smallCaps: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 },
    children: [new TextRun({ text: "RoboCassano27", font: "Georgia", italics: true, size: 30, color: "666666" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({ text: "IISS \u201cErodoto di Thurii\u201d, Cassano allo Ionio (CS), Italy", font: "Calibri", size: 22, color: "666666" })] }),

  H1("Abstract"),
  P("RoboCassano27 is a camera-based Rescue Line robot designed, built and programmed by five students of the Electronics and Robotics course of IISS \u201cErodoto di Thurii\u201d. A Raspberry Pi 5 runs our Python program with two wide-angle Pi Camera 3 modules: one looks down at the line, the other at the evacuation zone. Four YOLO11n neural networks, trained on our own photos and run in NCNN format, recognise green markers, gaps, the silver strip, the red line, victims, evacuation points and the exit. Before the robot moves, every answer of the AI is checked again with colour geometry or with the laser distance sensors. An Arduino Nano ESP32 reads three VL53L1X lasers, a BNO055 orientation sensor and the start switch. Four digital continuous-rotation servos drive the 3D-printed chassis with suspension, and a single arm with a gripper rescues the victims. What sets us apart is how we develop: every run records a black box with 10 samples per second, every problem becomes a numbered fix in a new software version with its own on/off switch, and every fix is tested before and after in our simulator or on recorded data. Between October and December 2026 this loop produced more than 70 versions and 189 fixes and brought our best full run on our field to 325 s. A boot menu lets us choose the version and the switches at the competition field without editing code."),

  H1("1.  Introduction"),
  H2("a.  Team"),
  P("Our school has competed in RoboCupJunior Rescue Line for about 10 years; the school team reached the World Championship in Eindhoven 2024. The current team has five members, guided by our mentor Prof. Giovanni Vaccaro, who reviews and merges every software version."),
  B([{ t: "Battista", b: true }, " \u2013 main programmer. He developed the line camera set-up (fixed focus, 20 frames per second, black threshold calibrated at start) and the seesaw behaviour, and proposed the \u201cfree search\u201d for victims after a lack of progress. Competitions: National Verbania 2024, National Pescara 2025, European Bari 2025, National Catania 2026, European Vienna 2026."]),
  B([{ t: "Gabriel", b: true }, " \u2013 vice-captain; design, electronics and mechanics. He draws the parts in Fusion 360, wires the electronics and fixes whatever breaks. Competitions: National Verbania 2024, National Pescara 2025, European Bari 2025, National Catania 2026, European Vienna 2026."]),
  B([{ t: "Gioele", b: true }, " \u2013 programmer for the evacuation zone and the exit. He built his own simulator and tested his version on 200 runs over 100 random maps; he also added the light measurements of both cameras. ", TODO("Past competitions: to be completed.")]),
  B([{ t: "Antonio", b: true }, " \u2013 assembler and mechanic. He prints, assembles and repairs the robot and keeps the wiring tidy. ", TODO("Past competitions: to be completed.")]),
  B([{ t: "Giuseppe", b: true }, " \u2013 documentation and registrations: Engineering Journal, Team Description Paper, poster and competition paperwork. ", TODO("Past competitions: to be completed.")]),

  H1("2.  Project Planning"),
  H2("a.  Overall Project Plan"),
  P([{ t: "Objective. ", b: true }, "A complete run with no lack of progress (LoP), 3 victims out of 3 in the right evacuation points, finished well inside the 8 minutes, on any field. Measurable targets: full run under 300 s, 0 LoP, exit from the zone in under 30 s after the last victim."]),
  P("We started from the robot and code used in the 2026 season and listed the requirements from the rules and from our own field (Table 1)."),
  ...TABLE("Requirements and our solutions", [2600, 2700, 4780],
    ["Requirement", "Constraint", "Our solution"], [
      ["Follow the line; gaps; intersections with green markers", "a green counts only before the crossing; tiles can be tilted", "Line camera + YOLO for the class, then a colour-geometry check of where each green is; gyro turns over the crossing"],
      ["Ramps, speed bumps, seesaw", "the robot must not tip or lose the line", "Pitch from the BNO055: ramp or obstacle test, seesaw detection, recovery when the robot stands on its nose"],
      ["Obstacles on the line", "go around and find the line again", "Front laser confirms the obstacle; side lasers and camera choose the free side and stop at the field edge"],
      ["Tunnels and doors", "25 cm height, doors 25-31 cm wide", "Robot 21.5 x 15.6 cm, 21 cm high; door centring with lasers and camera"],
      ["Evacuation zone: silver entry, 2 silver + 1 black victim, green and red points, black exit", "lighting changes; victims can touch each other", "Zone camera + 3 YOLO models; size and colour confirmation before grabbing; laser approach to the triangle"],
      ["8 minutes, LoP rules", "after a LoP the robot restarts from the last checkpoint", "The program keeps the state of the run after a LoP; free victim search after a LoP in the zone"],
      ["Different venues", "sunlight, dark areas, no wireless during runs", "Camera calibration with safety checks, LEDs on relays, light rescue during the run; dashboards only in the lab"],
    ]),
  P([{ t: "Plan and milestones. ", b: true }, "The work is split into milestones with an owner and a checkpoint (Table 2, Figure 1). Priorities follow the score: line following first, because the rescue multiplies its points, then victims, then the exit. Each new version is booked with an issue on GitHub, so two people never change the same part at the same time; the mentor review before every merge is our gate."]),
  ...TABLE("Milestones", [2900, 1700, 2300, 3180],
    ["Milestone", "Dates", "Owner", "Checkpoint"], [
      ["M1 Reliable base code: motors, PID, turns, zone entry and exit (V1-V39)", "6 Oct - 7 Nov 2026", "Battista, Gioele, mentor", "First full run to the red line: done 5 Nov (429 s)"],
      ["M2 Fixes driven by black boxes, line camera, light logging (V40-V65)", "8 Nov - 4 Dec 2026", "Battista, Gioele; Gabriel and Antonio (hardware)", "Full run under 400 s: done 16 Nov (325 s)"],
      ["M3 Robustness: Arduino, sunlight, boot menu, 200-run simulator test (V68-V72.2)", "5 - 18 Dec 2026", "Gioele, mentor", "V72.2 ready for the robot"],
      ["M4 Test V72.2 on the robot; power supply check", "Jan 2027", "whole team", "3 full runs with no program or power crash"],
      ["M5 Own YOLO model from full-size photos; AI accelerator test", "Jan - Feb 2027", "Battista, Gioele (proposed)", "Beats the current model (96%) on runs it has never seen"],
      ["M6 Faster zone: storage for 2-3 victims, exit under 30 s", "Feb - Mar 2027", "Gabriel, Antonio, Gioele (proposed)", "Best full run under 300 s"],
      ["M7 Engineering Journal, TDP, poster", "continuous", "Giuseppe + all", [TODO("Final version by the competition deadline (date to be confirmed)")]],
      [[TODO("National competition 2027 (place and date to be confirmed)")], [TODO("to be confirmed")], "whole team", "Robot and documents frozen one week before"],
    ]),
  ...FIG("timeline.png", PX * 0.86, "Season timeline: three phases and the main steps (from our CHANGELOG)"),
  P([{ t: "How we agreed and iterate. ", b: true }, "Every change follows the same loop (Figure 2): a test run on our field writes a black box; we analyse it second by second to find the physical cause; the fix goes into a new version with its own switch; it is tested before and after; automatic checks run on every pull request; the mentor reviews and merges; the new version goes on the robot. Past runs drive the next iteration: for example, the 6 Nov run showed that the exit took 187 s of 376 s, so the next version worked on the exit."]),
  ...FIG("ciclo.png", PX * 0.86, "Our development loop"),

  H2("b.  Integration Plan"),
  P("Figure 3 shows how the parts are connected. The Raspberry Pi 5 is the only decision maker. The line camera (440 x 260 pixels, 20 frames per second) and the zone camera are connected by CSI ribbon cables. The Arduino Nano ESP32 reads the three lasers, the BNO055 and the start switch and sends one text line about 50 times per second over USB serial at 230400 baud (distances, heading, roll, pitch, switches and a counter of sensor restarts). The Pi drives the servos through two PCA9685 boards on I2C: address 0x41 for the four wheels, 0x40 for the arm and the gripper. A relay on a GPIO pin switches the LEDs that light the line, and a limit switch tells the Pi that a victim is in the gripper."),
  P("Each part answers a requirement of Table 1: the cameras see the line, the greens and the zone; the lasers confirm obstacles, walls, doors and the triangle; the gyro gives turns in degrees and detects ramps and the seesaw; the Arduino keeps sensor reading away from the busy Pi."),
  ...FIG("hw.png", PX, "Integration diagram: power, sensors, controllers and actuators"),

  H1("3.  Hardware"),
  P("The robot is built on three levels: level 1 (servo plate) holds the battery and the three step-down converters; level 2 holds the two PCA9685 boards and the Arduino; level 3 holds the Raspberry Pi and the relay. The line camera looks straight down 12 cm in front of the wheels; the zone camera is tilted forward above it."),
  H2("a.  Mechanical Design and Manufacturing"),
  B([{ t: "Main structure: ", b: true }, "all structural parts are designed in Autodesk Fusion 360 and 3D printed by the team; no kit parts. The base is kept low to lower the centre of gravity. Size 21.5 x 15.6 cm, 21 cm high, so it passes under the 25 cm bridges and through doors of 25-31 cm."]),
  B([{ t: "Power train: ", b: true }, "four DS04-NFC digital continuous-rotation servos, one per wheel, mounted directly on the wheels. The rims are split in two halves that lock the tyre, inspired by the rims of the Vespa scooter; tyres are cast from silicone mixed with corn starch for grip; springs work as shock absorbers so the camera images stay sharp on bumps."]),
  B([{ t: "Rescue mechanism: ", b: true }, "a single arm moved by a DM996 metal-gear servo, with a gripper with rounded jaws driven by a second servo; a limit switch inside the gripper confirms the victim."]),
  ...FIGROW([["fianco.jpg", 200], ["sotto.jpg", 200], ["pinza.jpg", 200]], "The robot: side view, underside with the four servos, front with the gripper"),
  ...FIGROW([["ruota.jpg", 190], ["braccio.jpg", 250]], "CAD: split wheel rim (left) and gripper arm with jaws (right)"),
  P([{ t: "Tests and what they changed. ", b: true }, "Wall-following tests (black box, 23 Oct 2026) showed that the servos reach full speed almost at once: at speed 47 a steering value between -50 and +50 turns the robot only 0-5 degrees per second. The software now uses fewer, stronger corrections. The robot turns around the wheel axis, 11.5 cm behind the nose: turns at intersections now start with the wheels over the crossing. At doors one side of the robot could hook the post while the front laser saw free space: the robot now detects that it is not moving, backs up, shifts sideways and tries again. After the seesaw the robot sometimes stood on its nose (pitch -60 to -75 degrees): reversing only the front wheels puts it back on four wheels."]),

  H2("b.  Electronic Design and Manufacturing"),
  B([{ t: "Main controller: ", b: true }, "Raspberry Pi 5 (8 GB): two cameras, four neural networks and the whole strategy."]),
  B([{ t: "Sensors: ", b: true }, "3 VL53L1X laser distance sensors (left, front, right), BNO055 orientation sensor, start switch, limit switch in the gripper, two Pi Camera 3 Wide."]),
  B([{ t: "Sensor controller: ", b: true }, "Arduino Nano ESP32 with our firmware: it restarts a sensor that stops answering and keeps sending data while it does, so the Pi never waits."]),
  B([{ t: "Power: ", b: true }, "LiPo 3S 2200 mAh 50C (11.1 V). Three XL4015 step-down converters feed separately the Pi and the Arduino, the wheel servos and the arm servos, so servo current peaks do not disturb the logic."]),
  B([{ t: "Start switch: ", b: true }, "our \u201cBi-Switch\u201d starts the program and restarts the sensor board with a single movement."]),
  ...FIG("schema.jpg", PX * 0.80, "Wiring diagram (2026; the Arduino Nano is now an Arduino Nano ESP32)"),
  P([{ t: "Tests. ", b: true }, "The black box records the data rate of the Arduino. Real runs showed a frozen gyro (always -2, -2, 0), sudden compass jumps of +52 degrees in the middle of a turn, and the USB link lost when the start switch is turned off. The software now detects each case: it uses a heading estimated from the motors when the gyro freezes, removes jumps faster than 200 degrees per second, stops the motors and reopens the port when the Arduino disappears. Next test (January 2027): the Pi 5 can draw up to 7.5 A, so we will log its supply voltage and throttling during runs."]),

  H1("4.  Software"),
  P("The software is written in Python 3 on Raspberry Pi OS, with OpenCV, NumPy and Ultralytics YOLO. The main program has about 4,500 lines, plus modules for the robot hardware, the cameras, the parameters, the black box and the cockpit display. The Arduino firmware is written in C++."),
  H2("a.  General software architecture"),
  P("Figure 7 shows the structure. A boot menu (BIOS) starts at power on: it lets us choose the version, switch features on or off and check every part. The main loop runs the phases of the run: line following (PID on the line, intersections, gaps, obstacle, ramps, seesaw), entry into the evacuation zone, victims, exit, and stop on the red line. A separate thread reads the Arduino; the zone camera works in its own thread with a 1.5 s time limit. All parameters and switches live in one file. Every phase is wrapped so that an error in the code is logged and never ends the run."),
  ...FIG("sw.png", PX, "Software architecture"),
  P("Problems found during integration and how the code solves them: the program froze for 53 minutes waiting for the zone camera (now a time limit); the program decided with lasers at 0 while the Arduino was silent (now it waits for real data); a LoP used to reset the whole run (now the state is kept)."),
  H2("b.  Innovative solutions"),
  B([{ t: "AI with a second opinion. ", b: true }, "YOLO proposes, colours and lasers confirm. A green marker counts only if the colour geometry puts it before the crossing; a silver strip opens the zone only if the front laser sees the zone; a victim is grabbed only if a second photo and its colour agree."]),
  B([{ t: "Black box and moviola. ", b: true }, "Every run writes one file with 10 samples per second (lasers, gyro, motors, YOLO answers, events, small camera pictures). The same cockpit screen replays it like a video, so we see what the robot saw."]),
  B([{ t: "One fix, one version, one switch. ", b: true }, "189 numbered fixes, each with its reason in the code and its own switch in the boot menu, so a fix that goes wrong at a competition can be turned off in seconds."]),
  B([{ t: "Our own simulator and nightly tests. ", b: true }, "A Python simulator of our tiled field (ramps, tunnel, seesaw, light and shadows, real laser cone) runs every new version; an automated tester runs 16 races every night and writes a report."]),
  B([{ t: "AI lab. ", b: true }, "Tools that take photos from the black boxes, propose labels with colour rules, train YOLO11n and compare two models on runs they have never seen."]),
  P([{ t: "Testing. ", b: true }, "Each fix is proven with a before/after test on recorded data or in the simulator (Table 3)."]),
  ...TABLE("Examples of before/after tests", [3400, 3300, 1690, 1690],
    ["Problem", "Test", "Before", "After"], [
      ["False \u201cnot moving\u201d at the zone entry", "17 black boxes: all 10 false alarms had the front laser far away", "10 false alarms", "0 on the same data"],
      ["Green turn at the bottom of a descent", "simulator, distance of the wheels from the crossing when turning", "17.5 cm early", "0-0.5 cm"],
      ["Program frozen when the switch is turned off", "switch turned off at 74 different moments", "1 freeze", "0"],
      ["Sunlight during camera calibration", "real camera code with a fake camera, 3 light cases", "blind 90 / 30 / 90 s", "0 / 1 / 2 s"],
      ["Robot edge seen as a line (wide lens)", "photos from 2 real runs", "11 and 23 false intersections", "6 and 14"],
      ["Victim dropped far from the triangle", "real drop code, laser reading 0", "37 cm away", "4 cm"],
    ]),

  H1("5.  Performance evaluation"),
  P("We evaluate the robot in three ways: full runs on our school field with the black box, nightly simulator batteries, and tests of single parts on recorded data. Figure 8 shows the full runs of November 2026."),
  ...FIG("tempi.png", PX * 0.90, "Time to the red line of 12 full runs on our field, November 2026"),
  B("Our best full run took 325 s with 3 LoP and 3 victims out of 3 (16 Nov 2026). The runs over 480 s are those with many LoPs, mostly at roundabouts, the seesaw and the zone entry."),
  B("Where the time goes (run of 6 Nov): line 49 s, zone entry 33 s, victims 91 s, exit 187 s. The exit was the weakest part, so the next versions worked on it: 64 s on 9 Nov, 10-13 s in some later runs."),
  B("Simulator: on 16 nightly races V72 reached the end 12 times, V71 10 times; in 7 races the robot touched the door post going to the exit (about 13 s lost each), now on our list. Gioele\u2019s 200 races on 100 random maps: arrivals 55 \u2192 81, collisions 292 \u2192 195."),
  B("AI: on 2,013 hand-checked photos from the December runs the line model gives the right answer 96% of the time and sees 33 valid greens out of 38. Our first own model reached 82%, so the current model stays until we have full-size training photos."),
  P("Every analysis ends in an issue for one part of the robot, owned by one team member, and in a new version tested before and after."),

  H1("6.  Conclusion"),
  P("In one season our robot went from the code of the previous year to a complete run in 325 s, and our team learned to work like engineers: measure, change one thing, test, keep a record. The next steps are clear from our data: test V72.2 on the robot, check the power supply of the Raspberry Pi 5, train our own YOLO model with full-size photos, and make the evacuation zone faster with a victim storage. We want to reach the end of every run with no LoP."),

  HBIG("Appendix (optional)"),
  B("Code, black boxes, simulator and documentation: https://github.com/Giooooonni93/Robocassano27"),
  B([TODO("Videos of our runs: link to be added")]),

  HBIG("References"),
  B("RoboCupJunior Rescue Line Rules 2026 and TDP rubrics, RoboCupJunior Rescue Committee."),
  B("Ultralytics YOLO11 documentation, https://docs.ultralytics.com"),
  B("NCNN neural network inference framework, Tencent, https://github.com/Tencent/ncnn"),
  B("OpenCV and NumPy documentation."),
  B("Raspberry Pi 5 and Camera Module 3 documentation, Raspberry Pi Ltd."),
  B("Adafruit BNO055 and Pololu VL53L1X documentation."),
  B("Overengineering\u00b2, RoboCupJunior Rescue Line world champions 2024, public code and documents, https://github.com/Overengineering-squared/Overengineering-squared-RoboCup"),
  B("Claude (Anthropic), AI assistant used for black box analysis, code review and simulator tests; every change reviewed by the mentor and tested on the robot."),
];

// ---------- document ----------
const logoFirst = () => new Header({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [img("logo.png", 300)] })] });
const logoSmall = () => new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [img("logo.png", 140)] })] });
const pageFooter = () => new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
  children: [new TextRun({ children: [PageNumber.CURRENT], font: "Calibri", size: 20 })] })] });

const doc = new Document({
  creator: "RoboCassano27",
  title: "RoboCassano27 - Team Description Paper - RoboCupJunior Rescue Line 2027",
  styles: { default: { document: { run: { font: "Calibri", size: 22 } } } },
  numbering: { config: [{ reference: "bul", levels: [
    { level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 300 } } } },
    { level: 1, format: LevelFormat.BULLET, text: "\u25e6", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1080, hanging: 300 } } } }] }] },
  sections: [{
    properties: { titlePage: true, page: { size: { width: 12240, height: 15840 },
      margin: { top: 1080, bottom: 1080, left: 1080, right: 1080, header: 431, footer: 431 } } },
    headers: { first: logoFirst(), default: logoSmall() },
    footers: { first: pageFooter(), default: pageFooter() },
    children: body,
  }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(OUT, b); console.log("scritto", OUT, b.length, "byte; figure", fig, "tabelle", tab); });
