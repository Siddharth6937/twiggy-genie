import React, { useEffect, useState, useRef } from "react"; import { ChefHat, Send, ShoppingBag, LogOut, RefreshCw } from "lucide-react";
const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
export default function App() {
    const [token, setToken] = useState(localStorage.getItem("tg") || ""), [user, setUser] = useState(null), [mode, setMode] = useState("login"), [name, setName] = useState(""), [email, setEmail] = useState(""), [password, setPassword] = useState(""), [error, setError] = useState(""), [input, setInput] = useState(""), [busy, setBusy] = useState(false), [cart, setCart] = useState({ items: [], total: 0 }), [msgs, setMsgs] = useState([{ role: "assistant", text: "Hi! I'm Twiggy Genie. Ask me to find restaurants, browse menus or build your food cart." }]);
    const [previewBusy, setPreviewBusy] = useState(false);
    const previewLock = useRef(false);
    const headers = () => ({ "Content-Type": "application/json", "Authorization": "Bearer " + token });

    async function req(path, opts = {}) { let r = await fetch(API + path, { ...opts, headers: { ...headers(), ...(opts.headers || {}) } }), d = await r.json(); if (!r.ok) throw Error(d.detail || "Request failed"); return d }
    async function refresh() { try { setCart(await req("/api/cart")) } catch { } }
    useEffect(() => { if (token) req("/api/profile").then(setUser).catch(() => { localStorage.removeItem("tg"); setToken("") }) }, [token]);
    async function auth(e) { e.preventDefault(); try { let r = await fetch(API + (mode === "login" ? "/api/auth/login" : "/api/auth/register"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(mode === "login" ? { email, password } : { name, email, password, budget: 500 }) }); let d = await r.json(); if (!r.ok) throw Error(d.detail); localStorage.setItem("tg", d.access_token); setToken(d.access_token); setUser(d.user); setError("") } catch (e) { setError(e.message) } }
    async function send(e) { e.preventDefault(); if (!input.trim()) return; let text = input; setInput(""); setMsgs(m => [...m, { role: "user", text }]); setBusy(true); try { let d = await req("/api/chat", { method: "POST", body: JSON.stringify({ message: text }) }); setMsgs(m => [...m, { role: "assistant", text: d.reply, tools: d.tool_calls }]); refresh() } catch (e) { setMsgs(m => [...m, { role: "assistant", text: e.message }]) } finally { setBusy(false) } }
 async function preview() {
    if (previewLock.current) return;

    previewLock.current = true;
    setPreviewBusy(true);

    try {
        let d = await req("/api/orders/preview", { method: "POST" });

        setMsgs(m => [...m, {
            role: "assistant",
            text: `Order preview ₹${d.total}, ETA ${d.eta_minutes} min. Reply exactly: confirm ${d.confirmation_id}`
        }]);

    } catch (e) {
        setError(e.message);

    } finally {
        previewLock.current = false;
        setPreviewBusy(false);
    }
}
    if (!token || !user) return <div className="auth"><form onSubmit={auth}><h1><ChefHat /> Twiggy Genie</h1><p>AI food ordering assistant</p>{mode === "register" && <input placeholder="Name" value={name} onChange={e => setName(e.target.value)} required />}<input type="email" placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} required /><input type="password" placeholder="Password (8+ chars)" value={password} onChange={e => setPassword(e.target.value)} minLength="8" required />{error && <p className="error">{error}</p>}<button className="primary">{mode === "login" ? "Sign in" : "Create account"}</button><button type="button" className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>{mode === "login" ? "Create account" : "Back to login"}</button></form></div>;
    return <><header><b><ChefHat /> Twiggy Genie</b><span>{user.name} <button onClick={() => { localStorage.removeItem("tg"); setToken(""); setUser(null) }}><LogOut size={16} /></button></span></header><main><section className="chat"><div className="intro"><h1>What are you craving?</h1><p>Tell me your cuisine, budget or dietary preference.</p>{["Find veg Indian food under ₹250", "Show Chinese restaurants", "Suggest Jain-friendly meals", "What is in my cart?"].map(x => <button className="chip" onClick={() => setInput(x)}>{x}</button>)}</div><div className="messages">{msgs.map((m, i) => <article className={m.role} key={i}><div>{m.text}</div>{m.tools?.map((t, j) => <details key={j}><summary>Tool: {t.tool}</summary><pre>{JSON.stringify(t.result, null, 2)}</pre></details>)}</article>)}</div><form className="composer" onSubmit={send}><input value={input} onChange={e => setInput(e.target.value)} placeholder="Ask Twiggy Genie…" /><button disabled={busy}><Send /></button></form></section><aside><h2><ShoppingBag /> Your cart <button onClick={refresh}><RefreshCw size={15} /></button></h2>{cart.items?.length ? cart.items.map(x => <p className="item"><span>{x.dish}<small>{x.restaurant} · Qty {x.quantity}</small></span><b>₹{x.line_total}</b></p>) : <p className="empty">Your cart is empty.</p>}<h3>Total <b>₹{cart.total || 0}</b></h3><button
        className="primary"
        disabled={!cart.items?.length || previewBusy}
        onClick={preview}
    >
        {previewBusy ? "Preparing..." : "Review order"}
    </button>{error && <p className="error">{error}</p>}<small>Order is placed only after explicit confirmation.</small></aside></main></>
}
