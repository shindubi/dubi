/* 1위 선물 — 선물 카드(캔버스) + 질문 복사 + 공유 */
(function () {
  "use strict";

  function flash(btn, text) {
    var old = btn.textContent;
    btn.textContent = text;
    setTimeout(function () { btn.textContent = old; }, 1600);
  }

  async function copyText(text) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch (e) { /* fallthrough */ }
    var ta = document.createElement("textarea");
    ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.top = "-1000px";
    document.body.appendChild(ta); ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
    return ok;
  }

  // 질문 복사 버튼
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest(".copy-q");
    if (!b) return;
    copyText(b.getAttribute("data-q") || "").then(function (ok) {
      flash(b, ok ? "복사됐어요" : "복사에 실패했어요");
    });
  });

  // 선물 카드
  var dataEl = document.getElementById("gift-data");
  var dialog = document.getElementById("card-dialog");
  if (!dataEl || !dialog) return;
  var GIFT = JSON.parse(dataEl.textContent);
  var canvas = document.getElementById("card-canvas");
  var msg = document.getElementById("card-msg");
  var drawn = false;

  function wrap(ctx, text, maxW) {
    var lines = [], line = "";
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (ctx.measureText(line + ch).width > maxW && line) {
        lines.push(line); line = ch;
      } else {
        line += ch;
      }
    }
    if (line) lines.push(line);
    return lines;
  }

  function drawCard() {
    var W = canvas.width, H = canvas.height, c = canvas.getContext("2d");
    // 종이
    c.fillStyle = "#f7f0e1"; c.fillRect(0, 0, W, H);
    var g = c.createLinearGradient(0, 0, W, H);
    g.addColorStop(0, "rgba(255,255,255,.55)"); g.addColorStop(1, "rgba(190,160,110,.10)");
    c.fillStyle = g; c.fillRect(0, 0, W, H);
    // 테두리
    c.strokeStyle = "#1e232e"; c.lineWidth = 3; c.strokeRect(34, 34, W - 68, H - 68);
    c.strokeStyle = "#b09055"; c.lineWidth = 1.5; c.strokeRect(48, 48, W - 96, H - 96);

    var pad = 92;
    c.textBaseline = "top";
    // 머리글
    c.fillStyle = "#9a7434";
    c.font = '600 26px "Noto Serif KR", serif';
    c.fillText("GENRANK.COM  ·  " + (GIFT.week || "") + " 주  ·  AI 6곳", pad, pad + 4);

    // 제목
    c.fillStyle = "#1e232e";
    c.font = '900 104px "Noto Serif KR", serif';
    c.fillText(GIFT.name + "께", pad - 4, pad + 52);

    c.fillStyle = "#a8342a";
    c.font = '700 40px "Noto Serif KR", serif';
    c.fillText("AI 6곳이 가장 많이 부른 선물 1위", pad, pad + 186);

    c.strokeStyle = "#cdbfa6"; c.lineWidth = 2;
    c.beginPath(); c.moveTo(pad, pad + 258); c.lineTo(W - pad, pad + 258); c.stroke();

    // 세 가지
    var y = pad + 300;
    var picks = GIFT.picks || [];
    for (var i = 0; i < picks.length; i++) {
      var p = picks[i];
      c.fillStyle = "#a8342a";
      c.font = '900 78px "Noto Serif KR", serif';
      c.fillText(String(i + 1), pad, y - 6);

      c.fillStyle = "#1e232e";
      c.font = '700 25px "Pretendard", sans-serif';
      var ql = wrap(c, "Q. " + p.q, W - pad * 2 - 78);
      var yy = y + 8;
      c.fillStyle = "#5a6070";
      for (var k = 0; k < Math.min(ql.length, 2); k++) { c.fillText(ql[k], pad + 78, yy); yy += 34; }

      c.fillStyle = "#1e232e";
      c.font = '900 46px "Noto Serif KR", serif';
      var nl = wrap(c, p.name, W - pad * 2 - 78);
      for (var k2 = 0; k2 < Math.min(nl.length, 2); k2++) { c.fillText(nl[k2], pad + 78, yy + 2); yy += 56; }

      c.fillStyle = "#9a7434";
      c.font = '500 24px "Pretendard", sans-serif';
      c.fillText("24번 중 " + p.mentions + "번 언급 · 6곳 중 " + p.models + "곳", pad + 78, yy + 2);

      y = yy + 70;
      if (i < picks.length - 1) {
        c.strokeStyle = "#e2d7c2"; c.lineWidth = 1.5;
        c.beginPath(); c.moveTo(pad, y - 30); c.lineTo(W - pad, y - 30); c.stroke();
      }
    }

    // 꼬리
    c.fillStyle = "#4b5261";
    c.font = '500 24px "Pretendard", sans-serif';
    c.fillText("출처: GenRank.com — " + (GIFT.week || "") + " 주, AI 6곳의 답 24번을 세었습니다.", pad, H - pad - 34);
    c.fillStyle = "#9a7434";
    c.font = '700 24px "Noto Serif KR", serif';
    c.fillText("1위 선물", pad, H - pad - 78);
    drawn = true;
  }

  function cardText() {
    var lines = [GIFT.name + "께 — AI 6곳이 가장 많이 부른 선물 1위"];
    (GIFT.picks || []).forEach(function (p, i) {
      lines.push((i + 1) + ". " + p.name + " — " + p.q);
    });
    lines.push("출처: GenRank.com (" + (GIFT.week || "") + " 주)");
    return lines.join("\n");
  }

  var openBtn = document.getElementById("make-card");
  if (openBtn) {
    openBtn.addEventListener("click", async function () {
      if (!drawn) {
        try { if (document.fonts && document.fonts.load) { await document.fonts.load('900 46px "Noto Serif KR"'); await document.fonts.ready; } } catch (e) {}
        drawCard();
      }
      if (dialog.showModal) dialog.showModal(); else dialog.setAttribute("open", "");
      if (msg) msg.textContent = "";
    });
  }
  var closeBtn = document.getElementById("close-card");
  if (closeBtn) closeBtn.addEventListener("click", function () { dialog.close ? dialog.close() : dialog.removeAttribute("open"); });

  var saveBtn = document.getElementById("save-card");
  if (saveBtn) saveBtn.addEventListener("click", function () {
    canvas.toBlob(function (blob) {
      if (!blob) { if (msg) msg.textContent = "이미지를 만들지 못했어요."; return; }
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = GIFT.name + "_선물_1위.png";
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
      if (msg) msg.textContent = "이미지로 저장했어요.";
    }, "image/png");
  });

  var copyBtn = document.getElementById("copy-card");
  if (copyBtn) copyBtn.addEventListener("click", function () {
    copyText(cardText()).then(function (ok) { if (msg) msg.textContent = ok ? "문구를 복사했어요." : "복사에 실패했어요."; });
  });

  var shareBtn = document.getElementById("share-card");
  if (shareBtn && navigator.share) {
    shareBtn.hidden = false;
    shareBtn.addEventListener("click", function () {
      navigator.share({ title: "1위 선물 — " + GIFT.name + "께", text: cardText(), url: location.href }).catch(function () {});
    });
  }
})();
