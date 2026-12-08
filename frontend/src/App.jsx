import { Navigate, Route, Routes } from 'react-router-dom';
import MainMenu from './pages/MainMenu.jsx';
import CreateLobby from './pages/CreateLobby.jsx';
import JoinLobby from './pages/JoinLobby.jsx';
import RoomPage from './pages/RoomPage.jsx';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<MainMenu />} />
      <Route path="/create" element={<CreateLobby />} />
      <Route path="/join" element={<JoinLobby />} />
      <Route path="/lobby/:code" element={<RoomPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
