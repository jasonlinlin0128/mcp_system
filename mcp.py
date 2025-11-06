import subprocess
import os
import datetime
import logging
import coloredlogs
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Confirm

# --- 1. 組態設定 ---
# (您可以修改這些路徑)
PROMPTS_DIR = "prompts"
PLAYBOOKS_DIR = "playbooks"
OUTPUT_DIR = "output"

# Claude (PM) 的提示詞檔案
CLAUDE_PROMPT_FILE = os.path.join(PROMPTS_DIR, "claude_pm_prompt.txt")
# *** (新增) Claude (PM) 的專屬角色脈絡檔案 ***
CLAUDE_CONTEXT_FILE = os.path.join(PROMPTS_DIR, "claude_pm_context.md")

# Gemini (執行者) 的提示詞模板檔案
GEMINI_PROMPT_FILE = os.path.join(PROMPTS_DIR, "gemini_exec_prompt.txt")
# 此次任務要使用的 Playbook
PLAYBOOK_FILE = os.path.join(PLAYBOOKS_DIR, "web_component_playbook.md")

# 初始化 Rich Console
console = Console()

# --- 2. 輔助函式 ---

def setup_logging():
    """設定彩色日誌"""
    coloredlogs.install(level='DEBUG', fmt='%(asctime)s %(levelname)s %(message)s')
    logging.info("日誌系統已啟動。")

def read_file(filepath):
    """安全地讀取檔案內容"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        logging.error(f"錯誤：找不到檔案 {filepath}")
        return None
    except Exception as e:
        logging.error(f"讀取檔案時發生錯誤 {filepath}: {e}")
        return None

def call_claude_pm(user_command, prompt_file, context_file):
    """
    呼叫 Claude (PM) CLI 來生成 JSON 規格書
    (*** 已更新：增加了 context_file 參數 ***)
    """
    prompt_template = read_file(prompt_file)
    if not prompt_template:
        return None
    
    # 將使用者的指令填入提示詞模板
    full_prompt = prompt_template.replace("{user_command}", user_command)
    
    try:
        # 執行 claude-code CLI
        # *** (修改) 新增 "-c" 參數來指定角色脈絡檔 ***
        result = subprocess.run(
            [
                "claude-code",
                "-c", context_file,  # 強制 claude-code 使用我們指定的脈絡
                full_prompt         # 傳遞使用者指令
            ],
            capture_output=True,
            text=True,
            encoding='utf-8',
            check=True  # 如果指令失敗 (returncode != 0)，將拋出例外
        )
        # claude-code 會將 JSON 規格書輸出到 stdout
        return result.stdout.strip()
        
    except FileNotFoundError:
        logging.critical("錯誤：'claude-code' CLI 未找到。請確保它已安裝並在系統 PATH 中。")
        return None
    except subprocess.CalledProcessError as e:
        logging.error(f"Claude (PM) 執行失敗：\n{e.stderr}")
        return None
    except Exception as e:
        logging.error(f"呼叫 Claude (PM) 時發生未知錯誤：{e}")
        return None

def call_gemini_executor(spec_content, playbook_content, prompt_file):
    """
    呼叫 Gemini (Executor) CLI 來生成程式碼草稿
    """
    prompt_template = read_file(prompt_file)
    playbook = read_file(playbook_content)
    
    if not prompt_template or not playbook:
        logging.error("Gemini 的提示詞或 Playbook 缺失。")
        return None

    # 組合最終的提示詞
    full_prompt = prompt_template.replace("{spec_content}", spec_content)
    full_prompt = full_prompt.replace("{playbook_content}", playbook)
    
    try:
        # 執行 gemini-cli
        # 使用 "-p -" 參數，代表我們將從標準輸入 (stdin) 傳遞提示詞
        # 這是因為提示詞可能非常長 (包含規格書和 Playbook)
        result = subprocess.run(
            ["gemini-cli", "-p", "-"],
            input=full_prompt,  # 將 full_prompt 傳遞給 stdin
            capture_output=True,
            text=True,
            encoding='utf-8',
            check=True
        )
        # gemini-cli 會將程式碼草稿輸出到 stdout
        return result.stdout.strip()

    except FileNotFoundError:
        logging.critical("錯誤：'gemini-cli' CLI 未找到。請確保它已安裝並在系統 PATH 中。")
        return None
    except subprocess.CalledProcessError as e:
        logging.error(f"Gemini (Executor) 執行失敗：\n{e.stderr}")
        return None
    except Exception as e:
        logging.error(f"呼叫 Gemini (Executor) 時發生未知錯誤：{e}")
        return None

def save_output(content, prefix="draft"):
    """將內容儲存到 output 資料夾"""
    try:
        # 建立 output 資料夾 (如果不存在)
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        
        # 產生帶時間戳的檔名
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}_{timestamp}.html"  # 假設是 html
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            
        logging.info(f"檔案已成功儲存至：{filepath}")
        return filepath
    except Exception as e:
        logging.error(f"儲存檔案時發生錯誤：{e}")
        return None

# --- 3. 主執行流程 ---

def main():
    setup_logging()
    console.print(Panel("[bold bright_blue]AI 團隊協作系統 (MCP) 已啟動[/]", title="[white]MCP v1.1[/]", subtitle="[white]規格驅動開發[/]"))

    # [流程 1/5] 下達指令
    try:
        user_command = console.input("[bold yellow]>[/bold yellow] [cyan]請輸入您的高階專案指令：[/cyan]\n")
        if not user_command:
            console.print("[red]未輸入指令，流程終止。[/red]")
            return

        # [流程 2/5] Claude (PM) 規劃
        # *** 修正：使用 console.status() 作為 context manager ***
        with console.status("[bold green][PM] 正在呼叫 Claude (PM) 進行規劃...[/bold green]", spinner="dots") as status:
            # *** (修改) 傳入 CLAUDE_CONTEXT_FILE ***
            spec_content = call_claude_pm(user_command, CLAUDE_PROMPT_FILE, CLAUDE_CONTEXT_FILE)
        
        if not spec_content:
            console.print("[bold red]Claude (PM) 規劃失敗，請檢查日誌。[/bold red]")
            return
            
        console.print(Panel(spec_content, title="[green]Claude (PM) - 產出的 JSON 規格書[/green]", border_style="green"))

        # [流程 3/5] Gemini (Executor) 執行
        # *** 修正：使用 console.status() 作為 context manager ***
        with console.status("[bold green][EXEC] 正在呼叫 Gemini (Executor) 執行任務...[/bold green]", spinner="dots") as status:
            draft_content = call_gemini_executor(spec_content, PLAYBOOK_FILE, GEMINI_PROMPT_FILE)
        
        if not draft_content:
            console.print("[bold red]Gemini (Executor) 執行失敗，請檢查日誌。[/bold red]")
            return

        # 移除 gemini-cli 可能產生的 markdown 標記
        draft_content = draft_content.replace("```html", "").replace("```", "").strip()

        console.print(Panel(Markdown(draft_content), title="[green]Gemini (Executor) - 產出的程式碼草稿[/green]", border_style="blue"))

        # [流程 4/5] 您的「最終決定權」
        console.print("\n" + "="*50 + "\n")
        approve = Confirm.ask("[bold yellow][HUMAN] 是否批准此草稿並寫入檔案？[/bold yellow]")
        console.print("\n" + "="*50 + "\n")

        # [流程 5/5] 歸檔至 Obsidian (記憶體)
        if approve:
            console.print("[green]正在儲存檔案...[/green]")
            saved_path = save_output(draft_content, "web_component")
            if saved_path:
                console.print(Panel(f"流程成功完成。\n檔案已儲存至：[bold white]{saved_path}[/bold white]", title="[bold bright_green]MCP 任務完成[/bold bright_green]"))
            else:
                console.print("[bold red]儲存檔案時發生錯誤。[/bold red]")
        else:
            console.print("[yellow]操作已由使用者取消。檔案未儲存。[/yellow]")

    except KeyboardInterrupt:
        console.print("\n[bold red]偵測到使用者中斷，流程終止。[/bold red]")
    except Exception as e:
        logging.critical(f"MCP 發生未預期的嚴重錯誤：{e}")
        console.print(f"[bold red]MCP 發生未預期的嚴重錯誤：{e}[/bold red]")

if __name__ == "__main__":
    main()