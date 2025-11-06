Playbook: 規格書轉網頁元件 (Spec-to-Code)

這份 SOP 定義了如何將一份 JSON 規格書轉換為一個獨立的網頁元件。

1. 檔案結構

你必須生成一個單一的 HTML 檔案。
所有 CSS 和 JavaScript 都必須內嵌在該 HTML 檔案中。

2. 技術棧

HTML: 使用語義化的 HTML5 標籤。

CSS: 必須使用 Tailwind CSS (透過 CDN)。

 <script src="https://cdn.tailwindcss.com"></script>

JavaScript: 必須使用 Vanilla JavaScript。不要使用 jQuery、React 等任何框架。

3. 程式碼風格

HTML: 結構清晰，易於閱讀。

JavaScript:

所有 JS 程式碼必須放在 <body> 標籤結束前的 <script> 標籤內。

必須使用 DOMContentLoaded 事件監聽器來確保 DOM 已載入。

註解清晰，說明每個事件監聽器和函式的功能。

CSS (Tailwind):

使用 Tailwind class 來實現規格書中的所有樣式要求。

必須包含一個美觀的 body 背景色 (例如 bg-stone-100) 和 font-family。

4. 具體要求

元件容器：最外層的元件必須被一個容器 div 包裹，並使用 max-w-md mx-auto mt-10 p-6 等 class，使其在頁面中置中並有良好間距。

錯誤處理：如果規格書中有提到 JS 行為，你必須在 HTML 中包含一個預設隱藏的錯誤提示 div (例如 <div id="error-message" class="hidden text-red-500 mt-2"></div>)，以便在需要時顯示錯誤。

完整頁面：你生成的必須是一個完整的 HTML 檔案，包含 <!DOCTYPE html>, <html>, <head> (含 Tailwind CDN), 和 <body>。