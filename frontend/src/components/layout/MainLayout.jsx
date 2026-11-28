import StoreChat from '../chat/StoreChat';
import { useAuth } from '../../context/AuthContext';
import Header from './Header';
import './MainLayout.css';

export default function MainLayout({ children }) {
  const { user } = useAuth();
  const chatKey = `xoai.chat.v1.${user?.id ?? 'guest'}`;
  return (
    <div className="main-layout">
      <Header />
      <main className="main-content">
        {children}
      </main>
      <footer className="main-footer">
        <div className="footer-container">
          <p>© 2026 XOÀI. All rights reserved.</p>
        </div>
      </footer>
      {import.meta.env.VITE_AI_CHAT_ENABLED === 'true' && <StoreChat key={chatKey} storageKey={chatKey} />}
    </div>
  );
}
