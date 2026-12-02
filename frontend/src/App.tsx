import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

const BookingFlow = lazy(() => import("./pages/BookingFlow"));
const Manage = lazy(() => import("./pages/Manage"));
const Admin = lazy(() => import("./pages/Admin"));

export default function App() {
  return (
    <Suspense fallback={<div className="grid h-dvh place-items-center" role="status"><div className="size-7 animate-spin rounded-full border-4 border-pine-800 border-t-transparent" /></div>}>
      <Routes>
        <Route path="/" element={<BookingFlow />} />
        <Route path="/manage/:token" element={<Manage />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
