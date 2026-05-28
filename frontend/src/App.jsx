/**
 * @file App.jsx
 * @description 根元件（Root Component）。
 *
 * 目前只負責渲染唯一頁面 HomePage，
 * 若未來擴展多頁路由（react-router），此處為路由設定位置。
 */
import { HomePage } from "./pages/HomePage";

export default function App() {
  return <HomePage />;
}
