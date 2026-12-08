const $ = id => document.getElementById(id);
let game = null;
let busy = false;
const cardInfo = {
  "火": ["🔥", "fire", "火元素"], "水": ["💧", "water", "水元素"],
  "風": ["🌀", "wind", "風元素"], "土": ["🌱", "earth", "土元素"],
  "碰碰炸彈": ["💣", "bomb", "特殊卡"]
};
const avatars = ["🧙🏻‍♀️", "🧙🏽‍♂️", "🧙🏼‍♀️", "🧙🏾‍♂️"];
const outfits = ["rose", "azure", "mint", "amber"];
function esc(value) { return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

function renderNameFields() {
  const count = Number($("playerCount").value);
  $("nameFields").innerHTML = Array.from({length: count}, (_, i) =>
    `<label class="field">魔法師 ${i + 1}<input id="pname${i}" maxlength="16" placeholder="玩家 ${i + 1}" autocomplete="off"></label>`
  ).join("");
}
$("playerCount").addEventListener("change", renderNameFields);
renderNameFields();

async function api(url, body) {
  const response = await fetch(url, {
    method: body ? "POST" : "GET",
    headers: {"Content-Type": "application/json"},
    body: body ? JSON.stringify(body) : undefined
  });
  const data = await response.json();
  if (!response.ok || !data.ok) throw new Error(data.error || "連線發生問題");
  return data;
}

async function startGame() {
  const count = Number($("playerCount").value);
  const names = Array.from({length: count}, (_, i) => $(`pname${i}`).value.trim());
  $("startBtn").disabled = true;
  try {
    const data = await api("/api/new", {player_count: count, names});
    game = data.game;
    $("setup").classList.add("hidden");
    $("game").classList.remove("hidden");
    render();
  } catch (error) { showError(error.message); }
  finally { $("startBtn").disabled = false; }
}

async function act(action, extra = {}) {
  if (!game || busy) return;
  busy = true;
  render();
  try {
    const data = await api(`/api/action/${game.game_id}`, {action, ...extra});
    game = data.game;
    render();
  } catch (error) {
    showError(error.message);
    if (error.message.includes("找不到這場遊戲")) location.reload();
  } finally { busy = false; render(); }
}
function showError(message) {
  const status = $("status");
  if (status) status.textContent = `⚠️ ${message}`;
}

function cardHTML(card, index, clickable) {
  const [emoji, cls, label] = cardInfo[card] || ["❔", "bomb", "未知卡牌"];
  return `<button type="button" class="card ${cls} ${clickable ? "selectable" : "locked"}" ${clickable ? `data-discard="${index}"` : "disabled"} aria-label="${esc(label)}${clickable ? '，點擊棄置' : ''}"><span class="card-glint">✦</span><span class="emoji">${emoji}</span><span class="card-name">${esc(card)}</span></button>`;
}

function render() {
  if (!game) return;
  $("round").textContent = `回合 ${game.round}`;
  $("deckCount").textContent = `牌堆 ${game.deck_count} 張`;
  $("discardCount").textContent = `棄牌堆 ${game.discard_count} 張`;
  $("deckInfo").textContent = `剩餘 ${game.deck_count} 張`;
  $("discardInfo").textContent = game.discard_top ? `頂牌：${game.discard_top}｜共 ${game.discard_count} 張` : "目前沒有棄牌";
  $("status").textContent = busy ? "魔法能量傳送中…" : game.instructions;

  $("players").innerHTML = game.players.map((player, index) => {
    const canDiscard = !busy && ((game.phase === "discard" && index === game.current) ||
      (["recipient_discard", "recipient_extra_discard"].includes(game.phase) && index === game.recipient));
    const active = (index === game.current && ["draw", "discard"].includes(game.phase)) ||
      (index === game.recipient && ["recipient_discard", "recipient_extra_draw", "recipient_extra_discard"].includes(game.phase));
    let tag = "等待中";
    if (index === game.bomber && game.bomber !== null) tag = "💣 炸彈人";
    else if (index === game.recipient && game.recipient !== null) tag = "⚡ 拍桌最快";
    else if (active) tag = "目前操作";
    return `<article class="player-card ${active ? "active" : ""} outfit-${outfits[index]}">
      <div class="player-head"><div class="avatar">${avatars[index]}</div><div class="player-name"><b>${esc(player.name)}</b><small>${tag}</small></div><span class="hand-count">${player.hand_count} 張</span></div>
      <div class="hand">${player.hand.map((card, cardIndex) => cardHTML(card, cardIndex, canDiscard)).join("")}</div>
      <div class="player-foot">${canDiscard ? "👆 選擇一張手牌棄置" : `目前持有 ${player.hand_count} 張卡牌`}</div>
    </article>`;
  }).join("");

  const actions = [];
  if (busy) actions.push(`<div class="action-note">✨ 正在處理魔法操作…</div>`);
  else if (game.phase === "draw") actions.push(`<button class="btn primary wide" data-action="draw">🃏 ${esc(game.players[game.current].name)} 抽取一張卡牌</button>`);
  else if (game.phase === "recipient_extra_draw") actions.push(`<button class="btn primary wide" data-action="recipient_extra_draw">🃏 ${esc(game.players[game.recipient].name)} 額外抽牌</button>`);
  else if (["discard", "recipient_discard", "recipient_extra_discard"].includes(game.phase)) actions.push(`<div class="action-note">👆 請點選參賽魔法師手中的一張卡牌</div>`);
  else if (game.phase === "slap") actions.push(`<div class="action-note">💥 炸彈事件進行中，請在上方事件區選擇最快拍桌者</div>`);
  else if (game.phase === "won") actions.push(`<div class="winner"><div class="winner-cup">🏆✨🏆</div><div class="section-kicker">ELEMENT MASTER</div><h2>恭喜 ${esc(game.winner_name)}！</h2><p>成功集齊三張${esc(game.winner_element)}元素卡</p><div class="winner-title">元素大師・過關！</div><button class="btn primary" data-restart>再玩一場</button></div>`);
  else if (game.phase === "over") actions.push(`<div class="action-note">牌堆與棄牌堆皆無可用卡牌，遊戲結束。</div><button class="btn primary wide" data-restart>重新開始</button>`);
  $("actions").innerHTML = actions.join("");

  if (game.phase === "slap") {
    $("eventArea").innerHTML = `<div class="bomb-event"><div class="bomb-orb">💣</div><div><div class="section-kicker">SPECIAL EVENT</div><h2>碰碰炸彈啟動！</h2><p><b>${esc(game.players[game.bomber].name)}</b> 抽到炸彈，其他玩家快拍桌！</p><small>第一個按下按鈕的玩家視為最快拍桌者。</small></div><div class="slap-buttons">${game.players.map((player, i) => i === game.bomber ? "" : `<button class="btn gold" data-slap="${i}" ${busy ? "disabled" : ""}>✋ ${esc(player.name)} 拍桌</button>`).join("")}</div></div>`;
  } else $("eventArea").innerHTML = "";

  $("logs").innerHTML = game.logs.map(line => `<div class="log-entry">${esc(line)}</div>`).join("");
  $("logs").scrollTop = 0;
  document.querySelectorAll("[data-action]").forEach(button => button.addEventListener("click", () => act(button.dataset.action)));
  document.querySelectorAll("[data-slap]").forEach(button => button.addEventListener("click", () => act("slap", {player_index: Number(button.dataset.slap)})));
  document.querySelectorAll("[data-discard]").forEach(button => button.addEventListener("click", () => act("discard", {card_index: Number(button.dataset.discard)})));
  document.querySelectorAll("[data-restart]").forEach(button => button.addEventListener("click", restartGame));
}

async function restartGame() {
  if (!confirm("確定要重新開始這場元素大賽嗎？")) return;
  await startGame();
}
$("startBtn").addEventListener("click", startGame);
$("restartBtn").addEventListener("click", restartGame);
$("menuBtn").addEventListener("click", () => {
  if (!confirm("返回主選單？目前這場遊戲的進度將不會保留。")) return;
  game = null;
  $("game").classList.add("hidden");
  $("setup").classList.remove("hidden");
});

// V1.0 僅使用 Three.js 製作輕量魔法能量背景；完整 3D 工坊與角色留待第二階段。
async function initMagicBackdrop() {
  const canvas = $("magicCanvas");
  try {
    const THREE = await import("https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js");
    const renderer = new THREE.WebGLRenderer({canvas, alpha: true, antialias: true});
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.6));
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.1, 100);
    camera.position.z = 8;
    const group = new THREE.Group(); scene.add(group);
    const palette = [0xff8bba, 0x72d8ff, 0x9ce9c0, 0xc5a2ff, 0xffd879];
    for (let i = 0; i < 16; i++) {
      const geometry = new THREE.IcosahedronGeometry(0.12 + Math.random() * 0.18, 1);
      const material = new THREE.MeshBasicMaterial({color: palette[i % palette.length], wireframe: i % 3 === 0, transparent: true, opacity: 0.48});
      const mesh = new THREE.Mesh(geometry, material);
      mesh.position.set((Math.random() - 0.5) * 13, (Math.random() - 0.5) * 8, (Math.random() - 0.5) * 2);
      mesh.userData.speed = 0.001 + Math.random() * 0.003;
      group.add(mesh);
    }
    const resize = () => { renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); };
    addEventListener("resize", resize); resize();
    const animate = () => { requestAnimationFrame(animate); group.rotation.y += 0.00045; group.children.forEach((mesh, i) => { mesh.rotation.x += mesh.userData.speed; mesh.rotation.y += mesh.userData.speed * 0.7; mesh.position.y += Math.sin(Date.now() * 0.0004 + i) * 0.0008; }); renderer.render(scene, camera); };
    animate();
  } catch (error) {
    // Three.js CDN 不可用時由 CSS 背景維持可讀性，遊戲功能不受影響。
    canvas.classList.add("fallback");
    console.warn("Three.js 背景未載入，已使用 CSS 背景。", error);
  }
}
initMagicBackdrop();
