// =========================================================
// TIỆN ÍCH DÙNG CHUNG CHO TẤT CẢ CÁC TRANG
// =========================================================

/** Format số lớn: 1540000 → "1.5M", 980000 → "980K" */
function formatViews(n) {
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + "M";
  if (n >= 1_000)     return Math.round(n / 1_000) + "K";
  return n.toString();
}

/** Lấy emoji đại diện theo channel ID */
const CHANNEL_EMOJIS = ["🎮", "🔬", "💻", "🎵", "🏀", "🌍", "📱", "🎨"];
function channelEmoji(id) {
  // Lấy số cuối trong ID (vd: "c3" → 3)
  const num = parseInt(id.replace(/\D/g, "")) || 0;
  return CHANNEL_EMOJIS[num % CHANNEL_EMOJIS.length];
}

/** Đánh dấu sidebar item đang active dựa theo URL hiện tại */
document.addEventListener("DOMContentLoaded", function () {
  const path = window.location.pathname;
  document.querySelectorAll(".sidebar-item").forEach(function (el) {
    const href = el.getAttribute("href");
    if (href && path === href) {
      el.classList.add("active");
    }
  });
});
