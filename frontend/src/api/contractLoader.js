/**
 * @file contractLoader.js
 * @description API 合約版本管理模組（前後端共享常數的單一真相來源）。
 *
 * 問題背景：
 *   前端 UI 的評分等級標籤、警示等級、加工程度等列舉值，
 *   必須與後端 Python 端的定義嚴格同步。若各自硬編碼，版本升級時容易不一致。
 *
 * 解決方案：
 *   後端在 /api/contract 端點公開所有列舉常數（contract_version + 所有 enum class）。
 *   前端啟動時呼叫 loadContract() 一次，將常數寫入模組級別的 export 變數，
 *   之後所有元件 import 這些變數使用，永遠與後端定義保持一致。
 *
 * 版本保護：
 *   EXPECTED_CONTRACT_VERSION 必須與後端 CONTRACT_VERSION 一致，
 *   否則拋出 ContractVersionError，避免前後端靜默不相容。
 *
 * 使用範例：
 *   import { ScoreGrade, loadContract } from './contractLoader';
 *   await loadContract(); // 應用程式啟動時呼叫一次（main.jsx）
 *   if (grade === ScoreGrade.EXCELLENT) { ... }
 */

/** 前端預期的後端合約版本，與後端 CONTRACT_VERSION 必須一致 */
const EXPECTED_CONTRACT_VERSION = "4";

// 模組級別的載入狀態旗標，防止重複請求
let _loaded = false;
let _contract = null;

// 以下 export 變數在 loadContract() 執行後才會有值，初始為 null
export let CONTRACT_VERSION = null;
export let ScoreGrade = null;
export let RiskLevel = null;
export let ContributionDirection = null;
export let WarningLevel = null;
export let WarningCode = null;
export let ProcessingLevel = null;
export let GlycemicLoadCategory = null;
export let ProteinQualityTier = null;
export let TrafficLight = null;
export let NutriLensMetric = null;

export class ContractVersionError extends Error {
    constructor(received, expected) {
        super(
            `CONTRACT_VERSION_MISMATCH: expected v${expected}, got v${received}`,
        );
        this.name = "ContractVersionError";
        this.receivedVersion = received;
        this.expectedVersion = expected;
    }
}

// 從環境變數取得 API 基底 URL，移除尾端斜線以統一格式
const _raw = import.meta.env.VITE_API_BASE ?? "";
const API_BASE = _raw.replace(/\/$/, "");

/**
 * 從後端載入 API 合約並初始化所有列舉常數。
 * 此函式由 main.jsx 在應用程式啟動時呼叫一次。
 * 重複呼叫無副作用（有快取保護）。
 *
 * @throws {Error} 若 HTTP 請求失敗
 * @throws {ContractVersionError} 若合約版本不相容
 */
export async function loadContract() {
    if (_loaded) return;

    const res = await fetch(`${API_BASE}/api/contract`);
    if (!res.ok) {
        throw new Error(
            `[contractLoader] Failed to fetch /api/contract: HTTP ${res.status}`,
        );
    }

    const data = await res.json();

    if (data.contract_version !== EXPECTED_CONTRACT_VERSION) {
        throw new ContractVersionError(
            data.contract_version,
            EXPECTED_CONTRACT_VERSION,
        );
    }

    // 將後端回傳的所有列舉物件凍結後寫入模組級別變數
    CONTRACT_VERSION = Object.freeze(data.contract_version);
    ScoreGrade = Object.freeze(data.ScoreGrade);
    RiskLevel = Object.freeze(data.RiskLevel);
    ContributionDirection = Object.freeze(data.ContributionDirection);
    WarningLevel = Object.freeze(data.WarningLevel);
    WarningCode = Object.freeze(data.WarningCode);
    ProcessingLevel = Object.freeze(data.ProcessingLevel);
    GlycemicLoadCategory = Object.freeze(data.GlycemicLoadCategory);
    ProteinQualityTier = Object.freeze(data.ProteinQualityTier);
    TrafficLight = Object.freeze(data.TrafficLight);
    NutriLensMetric = Object.freeze(data.NutriLensMetric);

    _contract = data;
    _loaded = true;
}

/** 取得完整合約資料物件（載入前回傳 null） */
export function getContract() {
    return _contract;
}

/**
 * 驗證任意資料物件的合約版本，通常用於驗證 API 回應。
 * @param {object} data - 包含 contract_version 的 API 回應
 * @returns {object} 原始 data（驗證通過時直接回傳，方便鏈式呼叫）
 * @throws {ContractVersionError} 版本不符時拋出
 */
export function assertContractVersion(data) {
    if (data?.contract_version !== EXPECTED_CONTRACT_VERSION) {
        const received = data?.contract_version ?? "unknown";
        throw new ContractVersionError(received, EXPECTED_CONTRACT_VERSION);
    }
    return data;
}
