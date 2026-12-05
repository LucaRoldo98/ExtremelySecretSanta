import { Link, Route, Routes } from "react-router-dom";
import HomePage from "./pages/HomePage";
import GroupPage from "./pages/GroupPage";
import AdminPage from "./pages/AdminPage";
import AssignmentPage from "./pages/AssignmentPage";
import ChristmasDecor from "./components/ChristmasDecor";

export default function App() {
  return (
    <div className="app-shell">
      <ChristmasDecor />
      <header className="site-header">
        <Link className="brand" to="/">
          Secret Santa
        </Link>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/groups/:groupId" element={<GroupPage />} />
          <Route
            path="/groups/:groupId/assignment"
            element={<AssignmentPage />}
          />
          <Route path="/admin/:groupId" element={<AdminPage />} />
        </Routes>
      </main>
    </div>
  );
}
