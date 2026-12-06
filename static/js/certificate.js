// Renders the Certificate of Achievement on an HTML5 canvas,
// and provides "Download as PNG" and "Print certificate".
(() => {
  "use strict";

  const canvas = document.getElementById("certificateCanvas");
  const dataEl = document.getElementById("certData");
  if (!canvas || !dataEl) return;

  const data = JSON.parse(dataEl.textContent);
  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  const CX = W / 2;

  const COLORS = {
    paper: "#fffdf7",
    ink: "#1e1b4b",
    muted: "#5b5874",
    gold: "#b8860b",
    goldLight: "#f5d06f",
    indigo: "#4f46e5",
    purple: "#9333ea",
  };
  const FONTS = {
    serif: '"Playfair Display", Georgia, "Times New Roman", serif',
    script: '"Great Vibes", "Brush Script MT", cursive',
    sans: '"Poppins", "Segoe UI", Arial, sans-serif',
    mono: 'Consolas, "Courier New", monospace',
  };

  // ---------- helpers ----------
  const font = (weight, size, family) => `${weight} ${size}px ${family}`;

  // Draw text with letter spacing (works in every browser), centred on x.
  function spacedText(text, x, y, spacing) {
    const chars = [...text];
    const widths = chars.map((c) => ctx.measureText(c).width);
    const total = widths.reduce((a, b) => a + b, 0) + spacing * (chars.length - 1);
    let cursor = x - total / 2;
    const prevAlign = ctx.textAlign;
    ctx.textAlign = "left";
    chars.forEach((c, i) => {
      ctx.fillText(c, cursor, y);
      cursor += widths[i] + spacing;
    });
    ctx.textAlign = prevAlign;
  }

  // Shrink the font until the text fits the given width.
  function fitFont(text, weight, size, family, maxWidth, minSize = 24) {
    let s = size;
    ctx.font = font(weight, s, family);
    while (ctx.measureText(text).width > maxWidth && s > minSize) {
      s -= 2;
      ctx.font = font(weight, s, family);
    }
    return s;
  }

  // Wrap text into lines that fit maxWidth.
  function wrapLines(text, maxWidth) {
    const words = text.split(/\s+/);
    const lines = [];
    let line = "";
    words.forEach((w) => {
      const test = line ? `${line} ${w}` : w;
      if (ctx.measureText(test).width > maxWidth && line) {
        lines.push(line);
        line = w;
      } else {
        line = test;
      }
    });
    if (line) lines.push(line);
    return lines;
  }

  function goldGradient(x0, y0, x1, y1) {
    const g = ctx.createLinearGradient(x0, y0, x1, y1);
    g.addColorStop(0, "#a8740a");
    g.addColorStop(0.35, COLORS.goldLight);
    g.addColorStop(0.65, "#c9971c");
    g.addColorStop(1, "#8a5d06");
    return g;
  }

  function cornerOrnament(x, y, dirX, dirY) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(dirX, dirY);
    ctx.strokeStyle = goldGradient(0, 0, 120, 120);
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(0, 110);
    ctx.lineTo(0, 0);
    ctx.lineTo(110, 0);
    ctx.stroke();
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(18, 80);
    ctx.lineTo(18, 18);
    ctx.lineTo(80, 18);
    ctx.stroke();
    // diamond
    ctx.fillStyle = goldGradient(-12, -12, 12, 12);
    ctx.beginPath();
    ctx.moveTo(0, -14);
    ctx.lineTo(14, 0);
    ctx.lineTo(0, 14);
    ctx.lineTo(-14, 0);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function seal(x, y, r) {
    ctx.save();
    // ribbons
    ctx.fillStyle = COLORS.indigo;
    [[-1, -0.35], [1, 0.35]].forEach(([side, tilt]) => {
      ctx.save();
      ctx.translate(x + side * r * 0.35, y + r * 0.6);
      ctx.rotate(tilt);
      ctx.beginPath();
      ctx.moveTo(-r * 0.22, 0);
      ctx.lineTo(r * 0.22, 0);
      ctx.lineTo(r * 0.22, r * 1.05);
      ctx.lineTo(0, r * 0.85);
      ctx.lineTo(-r * 0.22, r * 1.05);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    });

    // scalloped outer edge
    const points = 36;
    ctx.beginPath();
    for (let i = 0; i <= points * 2; i++) {
      const angle = (Math.PI * i) / points;
      const rad = i % 2 === 0 ? r : r * 0.9;
      ctx.lineTo(x + rad * Math.cos(angle), y + rad * Math.sin(angle));
    }
    ctx.closePath();
    ctx.fillStyle = goldGradient(x - r, y - r, x + r, y + r);
    ctx.shadowColor = "rgba(0,0,0,0.25)";
    ctx.shadowBlur = 18;
    ctx.shadowOffsetY = 6;
    ctx.fill();
    ctx.shadowColor = "transparent";

    // inner discs
    ctx.beginPath();
    ctx.arc(x, y, r * 0.76, 0, Math.PI * 2);
    ctx.fillStyle = "#fff7dc";
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = COLORS.gold;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(x, y, r * 0.68, 0, Math.PI * 2);
    ctx.setLineDash([6, 8]);
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.setLineDash([]);

    // seal text
    ctx.fillStyle = COLORS.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = font(700, r * 0.36, FONTS.serif);
    ctx.fillText(`${Math.round(data.percentage)}%`, x, y - r * 0.05);
    ctx.font = font(600, r * 0.115, FONTS.sans);
    ctx.fillStyle = COLORS.gold;
    spacedText("EXCELLENCE", x, y + r * 0.33, 2);
    ctx.fillStyle = COLORS.muted;
    ctx.font = font(500, r * 0.11, FONTS.sans);
    spacedText("★ ★ ★", x, y - r * 0.42, 6);
    ctx.restore();
  }

  function signatureBlock(x, y, value, label, valueFont) {
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = COLORS.ink;
    ctx.font = valueFont;
    ctx.fillText(value, x, y - 18);
    ctx.strokeStyle = COLORS.gold;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x - 210, y);
    ctx.lineTo(x + 210, y);
    ctx.stroke();
    ctx.fillStyle = COLORS.muted;
    ctx.font = font(500, 26, FONTS.sans);
    spacedText(label.toUpperCase(), x, y + 46, 4);
    ctx.restore();
  }

  // ---------- main drawing ----------
  function draw() {
    ctx.clearRect(0, 0, W, H);
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "center";

    // Paper
    const paper = ctx.createRadialGradient(CX, H / 2, 100, CX, H / 2, W * 0.7);
    paper.addColorStop(0, "#ffffff");
    paper.addColorStop(1, "#f6f0e1");
    ctx.fillStyle = paper;
    ctx.fillRect(0, 0, W, H);

    // Subtle diagonal watermark lines
    ctx.save();
    ctx.globalAlpha = 0.035;
    ctx.strokeStyle = COLORS.indigo;
    ctx.lineWidth = 2;
    for (let i = -H; i < W; i += 36) {
      ctx.beginPath();
      ctx.moveTo(i, 0);
      ctx.lineTo(i + H, H);
      ctx.stroke();
    }
    ctx.restore();

    // Outer gradient frame
    const frame = ctx.createLinearGradient(0, 0, W, H);
    frame.addColorStop(0, COLORS.indigo);
    frame.addColorStop(0.5, COLORS.purple);
    frame.addColorStop(1, "#0e7490");
    ctx.lineWidth = 30;
    ctx.strokeStyle = frame;
    ctx.strokeRect(45, 45, W - 90, H - 90);

    // Inner gold frames
    ctx.lineWidth = 4;
    ctx.strokeStyle = goldGradient(0, 0, W, H);
    ctx.strokeRect(85, 85, W - 170, H - 170);
    ctx.lineWidth = 1.5;
    ctx.strokeRect(100, 100, W - 200, H - 200);

    // Corner ornaments
    cornerOrnament(120, 120, 1, 1);
    cornerOrnament(W - 120, 120, -1, 1);
    cornerOrnament(120, H - 120, 1, -1);
    cornerOrnament(W - 120, H - 120, -1, -1);

    // Platform mark
    ctx.fillStyle = COLORS.indigo;
    ctx.font = font(600, 28, FONTS.sans);
    spacedText("ONLINE QUIZ & ASSESSMENT PLATFORM", CX, 220, 6);

    // Title
    ctx.fillStyle = COLORS.ink;
    ctx.font = font(700, 128, FONTS.serif);
    spacedText("CERTIFICATE", CX, 370, 14);
    ctx.fillStyle = COLORS.gold;
    ctx.font = font(500, 40, FONTS.sans);
    spacedText("OF ACHIEVEMENT", CX, 440, 16);

    // Divider
    ctx.strokeStyle = goldGradient(CX - 300, 0, CX + 300, 0);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(CX - 300, 490);
    ctx.lineTo(CX - 30, 490);
    ctx.moveTo(CX + 30, 490);
    ctx.lineTo(CX + 300, 490);
    ctx.stroke();
    ctx.fillStyle = COLORS.gold;
    ctx.beginPath();
    ctx.moveTo(CX, 476);
    ctx.lineTo(CX + 14, 490);
    ctx.lineTo(CX, 504);
    ctx.lineTo(CX - 14, 490);
    ctx.closePath();
    ctx.fill();

    // Presented to
    ctx.fillStyle = COLORS.muted;
    ctx.font = font("italic 400", 38, FONTS.serif);
    ctx.fillText("This certificate is proudly presented to", CX, 580);

    // Recipient name
    ctx.fillStyle = COLORS.ink;
    const nameSize = fitFont(data.name, 400, 150, FONTS.script, 1400, 60);
    ctx.font = font(400, nameSize, FONTS.script);
    ctx.fillText(data.name, CX, 730);
    const nameWidth = Math.min(1400, Math.max(600, ctx.measureText(data.name).width + 120));
    ctx.strokeStyle = goldGradient(CX - nameWidth / 2, 0, CX + nameWidth / 2, 0);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(CX - nameWidth / 2, 770);
    ctx.lineTo(CX + nameWidth / 2, 770);
    ctx.stroke();

    // Achievement text
    ctx.fillStyle = COLORS.muted;
    ctx.font = font(400, 38, FONTS.sans);
    const line1 = `for successfully completing the ${data.category} assessment`;
    const lines = wrapLines(line1, 1650);
    let y = 860;
    lines.forEach((l) => {
      ctx.fillText(l, CX, y);
      y += 56;
    });

    // Score line with bold percentage
    const pre = "with an outstanding score of ";
    const pct = `${Number(data.percentage).toFixed(1)}%`;
    const post = ` (${data.score}/${data.total})`;
    ctx.font = font(400, 38, FONTS.sans);
    const wPre = ctx.measureText(pre).width;
    const wPost = ctx.measureText(post).width;
    ctx.font = font(700, 44, FONTS.sans);
    const wPct = ctx.measureText(pct).width;
    let x = CX - (wPre + wPct + wPost) / 2;
    ctx.textAlign = "left";
    ctx.font = font(400, 38, FONTS.sans);
    ctx.fillStyle = COLORS.muted;
    ctx.fillText(pre, x, y);
    x += wPre;
    ctx.font = font(700, 44, FONTS.sans);
    ctx.fillStyle = COLORS.indigo;
    ctx.fillText(pct, x, y);
    x += wPct;
    ctx.font = font(400, 38, FONTS.sans);
    ctx.fillStyle = COLORS.muted;
    ctx.fillText(post, x, y);
    ctx.textAlign = "center";

    // Bottom: date, seal, authority
    const baseY = 1160;
    signatureBlock(CX - 560, baseY, data.date, "Date of issue", font(600, 40, FONTS.serif));
    signatureBlock(CX + 560, baseY, "Quiz & Assess", "Authorized signature", font(400, 72, FONTS.script));
    seal(CX, 1070, 108);

    // Certificate ID
    ctx.fillStyle = COLORS.muted;
    ctx.font = font(500, 24, FONTS.mono);
    ctx.fillText(`Certificate ID: ${data.certificate_id}`, CX, H - 132);
  }

  // ---------- fonts, then draw ----------
  async function loadFonts() {
    if (!document.fonts || !document.fonts.load) return;
    const wanted = [
      `700 128px "Playfair Display"`,
      `italic 400 38px "Playfair Display"`,
      `400 150px "Great Vibes"`,
      `400 38px "Poppins"`,
      `600 28px "Poppins"`,
      `700 44px "Poppins"`,
    ];
    const timeout = new Promise((resolve) => setTimeout(resolve, 3000));
    await Promise.race([Promise.allSettled(wanted.map((f) => document.fonts.load(f))), timeout]);
  }

  const downloadBtn = document.getElementById("downloadCertBtn");
  const printBtn = document.getElementById("printCertBtn");

  loadFonts().then(() => {
    draw();
    downloadBtn.disabled = false;
    printBtn.disabled = false;
  });

  // ---------- Download as PNG ----------
  const fileName = () => {
    const slug = data.category.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
    return `certificate-${slug}-${data.certificate_id.slice(0, 8)}.png`;
  };

  downloadBtn.addEventListener("click", () => {
    canvas.toBlob((blob) => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = fileName();
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }, "image/png");
  });

  // ---------- Print ----------
  const printImage = document.getElementById("printImage");
  const preparePrint = () => {
    printImage.src = canvas.toDataURL("image/png");
    document.body.classList.add("printing-certificate");
  };
  const cleanupPrint = () => document.body.classList.remove("printing-certificate");

  window.addEventListener("beforeprint", preparePrint); // also covers Ctrl+P
  window.addEventListener("afterprint", cleanupPrint);

  printBtn.addEventListener("click", () => {
    preparePrint();
    // Wait for the image to decode before opening the print dialog.
    const go = () => window.print();
    if (printImage.decode) printImage.decode().then(go, go);
    else printImage.onload = go;
  });
})();
