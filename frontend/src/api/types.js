/**
 * @file types.js
 * @description API 合約型別定義 — RecommendationResponse v2
 *
 * 此檔案是前後端的正式契約文件。
 * 後端 Pydantic schema 與這裡的 JSDoc 定義應保持同步。
 * 當後端 api_version 升級時，在此新增新的型別，舊型別標記 @deprecated。
 *
 * 使用 JSDoc 而非 TypeScript，是為了避免引入 build step，
 * 但這些型別在 IDE 中仍可提供 autocomplete 與型別提示。
 *
 * 主要型別說明：
 *   - ScoreResponse       食品綜合評分（0-100 分 + 等級 + 標籤）
 *   - BadgeResponse       食品特性（NOVA 加工程度 / GL 升糖負荷 / 蛋白質品質）
 *   - WarningResponse     健康警示訊息
 *   - HighlightResponse   關鍵營養素摘要（熱量、蛋白質等）
 *   - ContributionResponse 評分貢獻分解（各營養素加扣分明細）
 *   - NutrientResponse    原始營養素數值
 *   - RecommendationResponse 完整食品推薦分析回應（最外層物件）
 */

/**
 * UI 顯示變體，對應後端 UIVariant 語意值。
 * @typedef {"success"|"info"|"warning"|"danger"|"neutral"} UIVariant
 */

/**
 * @typedef {object} ScoreResponse
 * @property {number}    value    原始分數 0–100
 * @property {string}    display  已格式化的顯示字串，如 "73"
 * @property {string}    grade    "A"|"B"|"C"|"D"|"E"
 * @property {string}    label    等級中文標籤，如「均衡」
 * @property {UIVariant} variant  對應的 UI 顯示變體
 */

/**
 * @typedef {object} BadgeResponse
 * @property {string}        type     徽章類型 "nova"|"gl"|"protein_quality"
 * @property {string}        label    顯示文字
 * @property {UIVariant}     variant  對應的 UI 顯示變體
 * @property {string|null}   tooltip  懸停提示文字（可為空）
 */

/**
 * @typedef {object} WarningResponse
 * @property {UIVariant} variant  警示嚴重程度的 UI 變體
 * @property {string}    icon     警示圖示，如 "🚫"|"⚠️"
 * @property {string}    message  警示訊息文字
 */

/**
 * @typedef {object} HighlightResponse
 * @property {string}      label         顯示標籤，如「熱量」
 * @property {string|null} value_display 已格式化的數值字串（可為空）
 * @property {string|null} unit          單位（可為空）
 */

/**
 * @typedef {object} ContributionResponse
 * @property {string}    key           營養素索引鍵，如 "protein"
 * @property {string}    name_zh       中文名稱，如「蛋白質」
 * @property {number}    score         貢獻分數絕對值（0 以上）
 * @property {UIVariant} variant        "success" 代表加分，"danger" 代表扣分
 * @property {string}    value_display 已格式化含符號，如 "+12.3"
 * @property {string}    description   tooltip 說明文字
 */

/**
 * @typedef {object} NutrientResponse
 * @property {string}      name  營養素名稱
 * @property {string}      value 數值字串
 * @property {string|null} unit  單位（可為空）
 */

/**
 * @typedef {object} FoodSuggestionResponse
 * @property {string} code     食品整合編號
 * @property {string} name     食品名稱
 * @property {string} category 食品分類
 */

/**
 * @typedef {object} RecommendationResponse
 * @property {"2"}                            api_version      API 版本號
 * @property {string}                         integration_code 食品整合編號
 * @property {string}                         sample_name_zh   食品中文名稱
 * @property {string|null}                    category_name    食品分類名稱（可為空）
 * @property {ScoreResponse}                  score            評分物件
 * @property {string}                         risk_level       風險等級文字
 * @property {BadgeResponse[]}                badges           特性徽章陣列
 * @property {Object.<string,HighlightResponse>} highlights    關鍵營養素摘要 Map
 * @property {WarningResponse[]}              warnings         健康警示陣列
 * @property {string[]}                       analysis_notes   技術備註陣列
 * @property {string[]}                       explanations     詳細說明段落陣列
 * @property {ContributionResponse[]}         contributions    評分貢獻分解陣列
 * @property {NutrientResponse[]}             core_nutrients   原始營養素列表
 */
