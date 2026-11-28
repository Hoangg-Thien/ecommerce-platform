import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { MessageCircle, Send, X } from 'lucide-react';
import './StoreChat.css';

const emptyChat = { sessionId: null, turns: [] };
const currency = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' });
const shopPaths = new Set(['/', '/cart', '/checkout', '/orders', '/login']);

function readChat(key) {
  try {
    const chat = JSON.parse(sessionStorage.getItem(key));
    if (typeof chat?.sessionId !== 'string' || !Array.isArray(chat.turns)) return emptyChat;
    const turns = chat.turns.slice(-20)
      .filter(turn => typeof turn?.message === 'string' && typeof turn.reply === 'string')
      .map(turn => ({ ...turn, products: productLinks(turn.products), links: shopLinks(turn.links) }));
    return { sessionId: chat.sessionId, turns };
  } catch { /* Tab storage can be unavailable. */ }
  return emptyChat;
}

function productLinks(products) {
  const links = new Map();
  for (const p of Array.isArray(products) ? products : []) {
    if (!Number.isSafeInteger(p?.id) || p.id < 1 || typeof p.name !== 'string') continue;
    links.set(p.id, { id: p.id, name: p.name, price: p.price });
  }
  return [...links.values()];
}

function shopLinks(links) {
  if (!Array.isArray(links)) return [];
  return links.filter(link => shopPaths.has(link?.path) && typeof link.label === 'string').slice(0, 3);
}

export default function StoreChat({ storageKey }) {
  const [open, setOpen] = useState(false);
  const [chat, setChat] = useState(() => readChat(storageKey));
  const [draft, setDraft] = useState('');
  const [pending, setPending] = useState('');
  const [error, setError] = useState('');
  const request = useRef(null);
  const launcher = useRef(null);
  const input = useRef(null);
  const log = useRef(null);

  useEffect(() => () => request.current?.abort(), []);
  useEffect(() => { if (open) input.current?.focus(); }, [open]);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [open, chat, pending, error]);

  function save(next) {
    setChat(next);
    try {
      if (next.sessionId) sessionStorage.setItem(storageKey, JSON.stringify(next));
      else sessionStorage.removeItem(storageKey);
    } catch { /* Keep the conversation available in memory. */ }
  }

  function close() {
    setOpen(false);
    launcher.current?.focus();
  }

  async function send(event) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || request.current) return;
    const controller = new AbortController();
    request.current = controller;
    const timeout = setTimeout(() => controller.abort(), 60000);
    setPending(message);
    setError('');
    setDraft('');
    try {
      const response = await fetch('/ai/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message, ...(chat.sessionId && { session_id: chat.sessionId }) }),
        credentials: 'omit',
        redirect: 'error',
        signal: controller.signal,
      });
      if (!response.ok) {
        if (response.status === 410) {
          save(emptyChat);
          setError('Cuộc trò chuyện đã hết hạn. Gửi lại câu hỏi để bắt đầu cuộc trò chuyện mới.');
        } else if (response.status === 429) {
          setError('XOÀI đang nhận nhiều câu hỏi. Bạn đợi một chút rồi gửi lại nhé.');
        } else if (response.status === 409) {
          setError('Trợ lý đang xử lý một tin nhắn trong cuộc trò chuyện này. Bạn thử lại sau nhé.');
        } else {
          throw new Error();
        }
        setDraft(message);
        return;
      }
      const data = await response.json();
      if (!data.session_id || typeof data.session_id !== 'string' || typeof data.reply !== 'string' || !data.reply.trim()) throw new Error();
      const turn = {
        message, reply: data.reply,
        products: productLinks(data.products), links: shopLinks(data.links),
      };
      save({ sessionId: data.session_id, turns: [...chat.turns, turn].slice(-20) });
    } catch {
      setError('XOÀI chưa thể trả lời. Bạn có thể gửi lại câu hỏi sau ít phút.');
      setDraft(message);
    } finally {
      clearTimeout(timeout);
      request.current = null;
      setPending('');
    }
  }

  return (
    <aside lang="vi" className="store-chat" aria-label="Tư vấn mua sắm">
      {open && (
        <section id="store-chat-panel" aria-labelledby="store-chat-title" className="store-chat-panel"
          onKeyDown={event => { if (event.key === 'Escape') close(); }}>
          <header>
            <h2 id="store-chat-title">Trợ lý XOÀI</h2>
            <button type="button" aria-label="Đóng trò chuyện" onClick={close}><X size={20} /></button>
          </header>
          <div className="store-chat-log" role="log" aria-label="Nội dung trò chuyện" ref={log}>
            {!chat.turns.length && !pending && <p>Bạn đang tìm sản phẩm nào?</p>}
            {chat.turns.map((turn, index) => (
              <div className="store-chat-turn" key={index}>
                <p className="store-chat-question">{turn.message}</p>
                <p>{turn.reply}</p>
                {turn.products.length > 0 && <ul>{turn.products.map(p => (
                  <li key={p.id}>
                    <Link to={`/product/${p.id}`} onClick={close}>{p.name}</Link>
                    {Number.isFinite(p.price) && <span>{currency.format(p.price)}</span>}
                  </li>
                ))}</ul>}
                {turn.links.length > 0 && <ul>{turn.links.map(link => (
                  <li key={link.path}><Link to={link.path} onClick={close}>{link.label}</Link></li>
                ))}</ul>}
              </div>
            ))}
            {pending && <><p className="store-chat-question">{pending}</p><p>XOÀI đang trả lời…</p></>}
            {error && <p className="store-chat-error" role="alert">{error}</p>}
          </div>
          <form onSubmit={send}>
            <input ref={input} value={draft} onChange={event => setDraft(event.target.value)}
              readOnly={!!pending} maxLength={1000} aria-label="Câu hỏi của bạn" placeholder="Nhập câu hỏi…" />
            <button type="submit" aria-label="Gửi câu hỏi" disabled={!draft.trim() || !!pending}><Send size={18} /></button>
          </form>
        </section>
      )}
      <button ref={launcher} type="button" className="store-chat-launcher"
        aria-controls={open ? 'store-chat-panel' : undefined} aria-expanded={open}
        onClick={() => open ? close() : setOpen(true)}>
        <MessageCircle size={19} /> Hỏi XOÀI
      </button>
    </aside>
  );
}
