// ポーカー旅：静的なページはそのまま配信し、/api/contact だけを処理する。
// 送られた内容は Cloudflare Email Routing で運営者のメールに転送する。
// 宛先のアドレスは、Cloudflare の画面で設定する秘密の変数 TO_ADDRESS に入れる（リポジトリには書かない）。
import { EmailMessage } from "cloudflare:email";
import { DurableObject } from "cloudflare:workers";
import AFF_IDS from "./aff_ids.json"; // 紹介リンクの id の一覧（build.py が data/affiliates.json から作る）
import REDIRECTS from "./redirects.json"; // 終わった大会のページ → 次回のページ（build.py が作る）

const FROM = "form@pokertabi.com";
const KINDS = ["掲載内容の訂正", "掲載の追加", "掲載の削除", "違法・グレーの疑いの通報", "その他"];
const MAX = { target: 200, body: 3000, source: 500, contact: 200 };

function b64(s) {
  const bytes = new TextEncoder().encode(s);
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}

function wrap(s, n = 76) { return s.replace(new RegExp(`(.{${n}})`, "g"), "$1\r\n"); }

function back(url, status, reason) {
  const u = new URL(`/contact/?sent=${status}`, url);
  if (reason) console.error("contact form:", reason); // 原因は公開せず、Cloudflare のログにだけ残す
  return Response.redirect(u.toString(), 303);
}

async function handleContact(request, env) {
  const url = new URL(request.url);
  const origin = request.headers.get("Origin") || "";
  if (origin && !/^https:\/\/(www\.)?pokertabi\.com$/.test(origin)) return new Response("forbidden", { status: 403 });
  const f = await request.formData();
  // 迷惑な投稿への対策：見えない入力欄に何か入っていたら捨てる。表示から 3 秒以内の送信も捨てる。
  if ((f.get("website") || "").toString().trim()) return back(url, "ok");
  const ts = Number(f.get("ts") || 0);
  if (!ts || Date.now() - ts < 3000) return back(url, "ok");
  const kind = (f.get("kind") || "").toString();
  const target = (f.get("target") || "").toString().trim().slice(0, MAX.target);
  const body = (f.get("body") || "").toString().trim().slice(0, MAX.body);
  const source = (f.get("source") || "").toString().trim().slice(0, MAX.source);
  const contact = (f.get("contact") || "").toString().trim().slice(0, MAX.contact);
  const agree = f.get("agree");
  if (!KINDS.includes(kind) || !body || !agree) return back(url, "invalid");
  if (!env.TO_ADDRESS) return back(url, "error", "no TO_ADDRESS");
  if (!env.MAILER) return back(url, "error", "no MAILER binding");
  const subject = `【ポーカー旅】${kind}：${target || "（対象の記載なし）"}`.slice(0, 120);
  const text = [
    `種類：${kind}`, `対象：${target}`, "", "内容：", body, "", `出典：${source}`, `連絡先：${contact || "（なし）"}`, "",
    `送信日時：${new Date().toISOString()}`, `国：${request.cf?.country || ""}`,
  ].join("\n");
  const raw = [
    `From: =?UTF-8?B?${b64("ポーカー旅 フォーム")}?= <${FROM}>`,
    `To: ${env.TO_ADDRESS}`,
    `Subject: =?UTF-8?B?${b64(subject)}?=`,
    `Message-ID: <${crypto.randomUUID()}@pokertabi.com>`,
    `Date: ${new Date().toUTCString()}`,
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=UTF-8",
    "Content-Transfer-Encoding: base64",
    "",
    wrap(b64(text)),
  ].join("\r\n");
  try {
    await env.MAILER.send(new EmailMessage(FROM, env.TO_ADDRESS, raw));
  } catch (e) {
    console.error("send failed", e && e.message);
    return back(url, "error", "send: " + (e && e.message || "unknown"));
  }
  return back(url, "ok");
}

// ---- 紹介リンクが押された回数（日本時間の日 × ページのパス × リンクの id。個人や端末は記録しない） ----
const PATH_OK = /^\/[a-z0-9/_.-]{0,100}$/;
function jstDay(ms = Date.now()) { return new Date(ms + 9 * 3600 * 1000).toISOString().slice(0, 10); }

export class Counter extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec("CREATE TABLE IF NOT EXISTS c (day TEXT, path TEXT, id TEXT, n INTEGER, PRIMARY KEY (day, path, id))");
  }
  add(day, path, id) {
    this.sql.exec("INSERT INTO c (day, path, id, n) VALUES (?, ?, ?, 1) ON CONFLICT (day, path, id) DO UPDATE SET n = n + 1", day, path, id);
  }
  stats(since) {
    const q = (s) => this.sql.exec(s, since).toArray();
    return {
      total: q("SELECT id, SUM(n) AS n FROM c WHERE day >= ? GROUP BY id ORDER BY n DESC"),
      byDay: q("SELECT day, id, SUM(n) AS n FROM c WHERE day >= ? GROUP BY day, id ORDER BY day, id"),
      byPage: q("SELECT path, id, SUM(n) AS n FROM c WHERE day >= ? GROUP BY path, id ORDER BY n DESC"),
      rows: q("SELECT day, path, id, n FROM c WHERE day >= ? ORDER BY day, path, id"),
    };
  }
}

async function handleCount(request, env) {
  if (request.method === "POST" && env.COUNTER) {
    try {
      const b = JSON.parse((await request.text()).slice(0, 300));
      const id = String(b.id || ""), path = String(b.p || "/").toLowerCase();
      if (AFF_IDS.includes(id) && PATH_OK.test(path)) {
        await env.COUNTER.get(env.COUNTER.idFromName("aff")).add(jstDay(), path, id);
      }
    } catch (e) { /* 数えられなくても画面には影響させない */ }
  }
  return new Response(null, { status: 204, headers: { "X-Robots-Tag": "noindex" } });
}

async function handleStats(url, env) {
  if (!env.COUNTER) return new Response("not configured", { status: 503 });
  const days = Math.min(400, Math.max(1, parseInt(url.searchParams.get("days") || "90", 10) || 90));
  const since = jstDay(Date.now() - (days - 1) * 86400 * 1000);
  const s = await env.COUNTER.get(env.COUNTER.idFromName("aff")).stats(since);
  return Response.json({ since, ...s }, { headers: { "X-Robots-Tag": "noindex", "Cache-Control": "no-store" } });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    // http と www を https://pokertabi.com に統一する（検索で同じページが重複して数えられないように）
    if (url.protocol === "http:" || url.hostname === "www.pokertabi.com") {
      url.protocol = "https:"; url.hostname = "pokertabi.com";
      return Response.redirect(url.toString(), 301);
    }
    const key = url.pathname.endsWith("/") ? url.pathname : url.pathname + "/";
    if (REDIRECTS[key]) return Response.redirect(new URL(REDIRECTS[key], url).toString(), 301);
    if (url.pathname === "/e") return handleCount(request, env);
    if (url.pathname === "/stats.json") return handleStats(url, env);
    if (url.pathname === "/api/contact") {
      if (request.method !== "POST") return new Response("method not allowed", { status: 405 });
      return handleContact(request, env);
    }
    return env.ASSETS.fetch(request);
  },
};
