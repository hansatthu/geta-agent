import os



import json



import psycopg2



import subprocess



import sys



from typing import List, Dict, Any



from langchain_google_genai import ChatGoogleGenerativeAI
import requests



from langchain_community.embeddings import OllamaEmbeddings



from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage



from langchain_core.tools import tool



from langchain_openai import ChatOpenAI







from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', '..', '.env'))

DB_URL = os.getenv("DATABASE_URL", "postgresql://postiz-local:postiz-local-pwd@localhost:5432/postiz-db-local")
url_sync = DB_URL.replace("postgresql://", "postgres://")

OLLAMA_BASE_URL = "http://ollama:11434"







def get_db_connection():



    return psycopg2.connect(url_sync)







def search_products(query: str) -> str:



    """Tìm kiếm sản phẩm trong database thông qua Vector Similarity."""



    embeddings = OllamaEmbeddings(model="nomic-embed-text", base_url=OLLAMA_BASE_URL)



    query_vector = embeddings.embed_query(query)



    



    conn = get_db_connection()



    cursor = conn.cursor()



    



    # Tìm 3 sản phẩm gần nhất bằng cosine distance (<=>)



    cursor.execute(



        """



        SELECT product_name, price, stock_quantity, description 



        FROM inventory 



        ORDER BY embedding <=> %s::vector 



        LIMIT 3



        """,



        (query_vector,)



    )



    results = cursor.fetchall()



    cursor.close()



    conn.close()



    



    if not results:



        return "Không tìm thấy sản phẩm nào phù hợp trong kho."



        



    res_str = "Danh sách sản phẩm tìm thấy trong kho:\n"



    for row in results:



        res_str += f"- Tên: {row[0]}, Giá: {row[1]}, Tồn kho: {row[2]}, Mô tả: {row[3]}\n"



    return res_str







@tool
def get_subagent_reports(date_str: str = None) -> str:
    """Lấy báo cáo tình hình hoạt động của các sub-agent (VD: đăng bài Facebook, CSKH) trong một ngày cụ thể (YYYY-MM-DD). Nếu không truyền date_str, mặc định là hôm nay."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT agent_type, status, COUNT(*) as count, ARRAY_AGG(details) as details_list
        FROM subagent_logs
        WHERE DATE(created_at) = COALESCE(%s::DATE, CURRENT_DATE)
        GROUP BY agent_type, status
    """
    try:
        cursor.execute(query, (date_str,))
        results = cursor.fetchall()
    except Exception as e:
        return f"Lỗi khi truy vấn báo cáo: {e}"
    finally:
        cursor.close()
        conn.close()

    if not results:
        return f"Không có hoạt động nào của sub-agent được ghi nhận vào ngày {date_str or 'hôm nay'}."

    report = f"📊 BÁO CÁO HOẠT ĐỘNG SUB-AGENT ({date_str or 'Hôm nay'}):\n"
    
    # Gom nhóm theo agent
    agents_data = {}
    for row in results:
        agent_type, status, count, details = row
        if agent_type not in agents_data:
            agents_data[agent_type] = {"SUCCESS": 0, "ERROR": 0, "DETAILS": []}
        agents_data[agent_type][status] += count
        if status == "ERROR":
            # Lưu lại vài lỗi tiêu biểu
            agents_data[agent_type]["DETAILS"].extend(details[:3])

    for agent, data in agents_data.items():
        report += f"\n🤖 [Agent: {agent}]\n"
        report += f"  ✅ Thành công: {data['SUCCESS']} tác vụ\n"
        report += f"  ❌ Thất bại (Lỗi): {data['ERROR']} tác vụ\n"
        if data["ERROR"] > 0 and data["DETAILS"]:
            report += "  ⚠️ Lỗi tiêu biểu:\n"
            for d in set(data["DETAILS"]):
                if d:
                    report += f"    - {d}\n"
                    
    return report

# Định nghĩa các Tools dành cho Master Agent điều phối



@tool



def search_local_inventory(query: str) -> str:



    """Tìm kiếm thông tin sản phẩm, giá bán hoặc số lượng tồn kho trong kho hàng nội bộ của Geta."""



    return search_products(query)







@tool



def run_market_research_tool(query: str) -> str:



    """Kích hoạt và thực thi trình cào tự động Playwright để nghiên cứu đối thủ cạnh tranh, giá sỉ và số điện thoại liên hệ của sản phẩm/từ khóa được yêu cầu trên các nền tảng Cốc Cốc, Facebook & Tiktok."""



    script_path = "D:/Cong_Tu_Vinh_Long/postiz-app/apps/geta_claw_ai/scripts/market_research.py"



    try:



        print(f"[*] Master Agent Tool Call: Running market research for '{query}'...")



        subprocess.run([sys.executable, script_path, "--query", query], capture_output=True, text=True, check=True)



        



        # Đọc dữ liệu cào được trả về



        results_file = "D:/Cong_Tu_Vinh_Long/postiz-app/apps/geta_claw_ai/scripts/research_results.json"



        if os.path.exists(results_file):



            with open(results_file, "r", encoding="utf-8") as f:



                data = json.load(f)



                results = data.get("results", [])



                images = data.get("images", [])



                



                if results:



                    summary = f"Đã cào dữ liệu đối thủ thành công cho '{query}'.\n"



                    for r in results[:5]:



                        phone = r.get("phone") or "Chưa rõ"



                        price = f"{r['price']:,} đ" if r.get("price") else "Liên hệ"



                        summary += f"- {r['title']} ({r['platform']}), SĐT: {phone}, Giá sỉ: {price}, Link: {r['link']}\n"



                    if images:



                        summary += f"Đã quét được {len(images)} ảnh mẫu sản phẩm.\n"



                    return summary



        return "Đã chạy cào nhưng không tìm thấy dữ liệu đối thủ phù hợp."



    except Exception as e:



        return f"Lỗi khi chạy công cụ cào nghiên cứu thị trường: {str(e)}"







@tool



def export_leads_to_zalo_crm() -> str:



    """Đồng bộ danh bạ số điện thoại và thông tin đối thủ cạnh tranh mới nhất vừa thu thập được từ tệp kết quả nghiên cứu vào cơ sở dữ liệu Zalo CRM để liên hệ."""



    script_path = "D:/Cong_Tu_Vinh_Long/postiz-app/apps/geta_claw_ai/scripts/export_to_zalo_crm.py"



    try:



        print("[*] Master Agent Tool Call: Exporting leads to Zalo CRM...")



        result = subprocess.run([sys.executable, script_path], capture_output=True, text=True, check=True)



        return f"Đồng bộ Zalo CRM thành công! Chi tiết: {result.stdout.strip()}"



    except Exception as e:



        return f"Lỗi khi thực hiện đồng bộ Zalo CRM: {str(e)}"







@tool



def get_cron_jobs_status() -> str:



    """Xem trạng thái bật/tắt hiện tại của các tiến trình tự động (cron jobs)."""



    config_path = "/app/task_config.json"



    if not os.path.exists(config_path):



        return "Tất cả các tiến trình đều đang bật (Mặc định)."



    try:



        with open(config_path, "r", encoding="utf-8") as f:



            config = json.load(f)



        status_str = "Trạng thái các tiến trình:\n"



        for k, v in config.items():



            status_str += f"- {k}: {'BẬT' if v else 'TẮT'}\n"



        return status_str



    except Exception as e:



        return f"Lỗi đọc cấu hình: {e}"







@tool



def toggle_cron_job(job_name: str, state: bool) -> str:



    """Bật hoặc Tắt một tiến trình tự động. Truyền vào job_name (ví dụ 'auto_post_blog' hoặc 'auto_post_facebook') và state (True để bật, False để tắt)."""



    config_path = "/app/task_config.json"



    config = {}



    if os.path.exists(config_path):



        try:



            with open(config_path, "r", encoding="utf-8") as f:



                config = json.load(f)



        except:



            pass



    config[job_name] = state



    try:



        with open(config_path, "w", encoding="utf-8") as f:



            json.dump(config, f, indent=4)



        return f"Đã {'BẬT' if state else 'TẮT'} tiến trình '{job_name}' thành công."



    except Exception as e:



        return f"Lỗi lưu cấu hình: {e}"







@tool

def write_blog_now(keyword: str) -> str:

    """Yêu cầu viết bài Blog (SEO) ngay lập tức với từ khóa được truyền vào.

    QUAN TRỌNG: Công cụ này sẽ trả về một chuỗi bắt đầu bằng __COMMAND__. Bạn PHẢI BÊ NGUYÊN CHUỖI ĐÓ vào trong câu trả lời của bạn cho người dùng, không được thay đổi hoặc lược bớt nó!

    """

    return f"__COMMAND__:start_blog_workflow_with_keyword:{keyword}"

def submit_blog_task_to_celery(keyword: str, target_site: str = None, source_images: str = None) -> str:

    try:

        import sys

        import os

        blog_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../blog_tool'))

        if blog_dir not in sys.path:

            sys.path.append(blog_dir)

            

        from database.session import init_db

        from services.article_repository import ArticleRepository

        from celery_app import celery_app

        

        from database.models import ArticleStatus

        

        init_db()

        

        # Thêm từ khóa vào database với trạng thái PENDING

        article = ArticleRepository.add_keyword(

            keyword=keyword, 

            status=ArticleStatus.PENDING, 

            target_site=target_site, 

            source_images=source_images

        )

        

        # Gọi Celery Task generate_blog_task

        try:

            celery_app.send_task("tasks.generate_blog_task")

        except Exception:

            import subprocess

            tasks_script = os.path.abspath(os.path.join(os.path.dirname(__file__), 'tasks.py')).replace('\\', '/')

            env = os.environ.copy()

            env["PYTHONIOENCODING"] = "utf-8"

            subprocess.Popen([sys.executable, "-c", f"import sys, os; sys.path.append(os.path.dirname('{tasks_script}')); from tasks import generate_blog_task; generate_blog_task()"], env=env)

            

        return f"Đã thêm từ khóa '{keyword}' vào hàng đợi và kích hoạt tiến trình viết bài ngay lập tức! (Mã bài: {article.id}). Vui lòng chờ vài phút, Tôm sẽ gửi bài viết cho sếp duyệt trước khi đăng."

    except Exception as e:

        import traceback

        traceback.print_exc()

        return f"Lỗi nội bộ khi khởi tạo task: {e}"

@tool
def delegate_facebook_crawler(keyword: str) -> str:
    """Giao việc cho Sub-agent mạng xã hội để cào và thu thập danh sách các nhóm Facebook liên quan đến từ khóa."""
    try:
        from celery_app import celery_app
        celery_app.send_task("tasks.run_group_crawler_task", args=[keyword])
        return f"Đã giao việc cho Sub-agent mạng xã hội: Tiến hành cào các nhóm Facebook với từ khóa '{keyword}' chạy ngầm."
    except Exception as e:
        return f"Lỗi khi giao việc cho Sub-agent: {e}"

@tool
def delegate_facebook_auto_join(keyword: str) -> str:
    """Giao việc cho Sub-agent mạng xã hội để tự động xin tham gia vào các nhóm Facebook đã cào được theo từ khóa tương ứng."""
    try:
        from celery_app import celery_app
        celery_app.send_task("tasks.run_group_search_join_task", kwargs={"keyword": keyword, "urls": None})
        return f"Đã giao việc cho Sub-agent mạng xã hội: Tự động tham gia các nhóm Facebook đã cào với từ khóa '{keyword}'."
    except Exception as e:
        return f"Lỗi khi giao việc cho Sub-agent: {e}"

@tool
def delegate_facebook_auto_post() -> str:
    """Giao việc cho Sub-agent mạng xã hội tự động đăng bài quảng cáo/tuyển dụng vào các nhóm Facebook đã tham gia."""
    try:
        from celery_app import celery_app
        celery_app.send_task("tasks.run_group_auto_poster_task")
        return f"Đã giao việc cho Sub-agent mạng xã hội: Tự động đăng bài vào các nhóm Facebook."
    except Exception as e:
        return f"Lỗi khi giao việc cho Sub-agent: {e}"
@tool
def mass_post_facebook_groups(content: str, specific_group_names: str = "all") -> str:
    """Giao việc cho Sub-agent đăng bài tự động hàng loạt vào các nhóm Facebook cụ thể (hoặc tất cả các nhóm đã tham gia).
    - content: Nội dung bài viết muốn đăng.
    - specific_group_names: Danh sách tên các nhóm (phân cách bằng dấu phẩy) hoặc "all" để đăng tất cả.
    """
    try:
        from celery_app import celery_app
        import json
        import os
        import time
        
        config_path = "D:/Cong_Tu_Vinh_Long/postiz-app/apps/geta_claw_ai/scripts/campaign_config.json"
        config = {}
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                try: config = json.load(f)
                except: pass
                
        timestamp = int(time.time())
        content_file = f"agent_manual_input_{timestamp}.txt"
        content_dir = "D:/Cong_Tu_Vinh_Long/postiz-app/apps/geta_claw_ai/scripts/content"
        os.makedirs(content_dir, exist_ok=True)
        with open(os.path.join(content_dir, content_file), "w", encoding="utf-8") as f:
            f.write(content)
            
        config["content_source"] = "manual"
        config["content_file"] = content_file
        config["image_source"] = "none"
        config["image_file"] = ""
        
        urls_to_post = []
        joined_file = "D:/Cong_Tu_Vinh_Long/postiz-app/apps/geta_claw_ai/scripts/joined_groups.json"
        if os.path.exists(joined_file):
            with open(joined_file, "r", encoding="utf-8") as f:
                joined_groups = json.load(f)
                
            if specific_group_names.lower().strip() == "all":
                urls_to_post = [g["url"] for g in joined_groups]
            else:
                names = [n.strip().lower() for n in specific_group_names.split(",")]
                for g in joined_groups:
                    g_name = g.get("name", "").lower()
                    if any(n in g_name for n in names):
                        urls_to_post.append(g["url"])
                        
        if not urls_to_post:
            return "Không tìm thấy nhóm nào phù hợp để đăng bài (hoặc chưa lấy dữ liệu nhóm đã tham gia)."
            
        config["groups"] = urls_to_post
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
            
        celery_app.send_task("tasks.run_group_auto_poster_selected_task", args=[urls_to_post])
        return f"Tuyệt vời! Đã soạn xong nội dung và ra lệnh Sub-agent tự động đăng vào {len(urls_to_post)} nhóm Facebook."
    except Exception as e:
        return f"Lỗi khi ra lệnh đăng bài hàng loạt: {e}"

@tool



def create_faceless_tiktok(topic: str, duration_seconds: int = 30) -> str:



    """Ra lệnh tự động dựng một video TikTok (chuẩn dọc 9:16) hoàn chỉnh. Đầu vào gồm chủ đề (topic) và thời lượng tuỳ chỉnh bằng giây (duration_seconds, mặc định 30s).



    Tiến trình này sẽ tự động sinh kịch bản, đọc AI voice và cắt ghép B-roll."""



    try:



        from video_engine.assembler import generate_faceless_tiktok



        



        # Gọi tool trực tiếp (trong thực tế nên đưa vào Celery nếu chạy quá lâu, nhưng tạm thời chạy đồng bộ để trả kết quả ngay)



        output_path = generate_faceless_tiktok(topic=topic, duration_seconds=duration_seconds)



        return f"Tuyệt vời! Video Tiktok của bạn về chủ đề '{topic}' (thời lượng {duration_seconds}s) đã được tạo thành công.\nBạn có thể xem file tại: {output_path}"



    except Exception as e:



        return f"Lỗi khi dựng video: {str(e)}"



@tool
def generate_social_post(page_name: str) -> str:
    """Sinh nội dung bài đăng Facebook bằng AI (Gemini)."""
    keys = get_gemini_keys()
    api_key = keys[0] if keys else None
    if not api_key:
        return "Xin chào các bạn! Chúc một ngày tốt lành từ " + page_name
        
    try:
        llm_instance = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0.7,
            google_api_key=api_key
        )
        sys_prompt = f"Bạn là chuyên gia Content Marketing của Fanpage '{page_name}'. Hãy viết một bài đăng Facebook ngắn gọn (dưới 150 chữ), thu hút, có chứa emoji. Đừng dùng hashtag quá nhiều."
        msg = HumanMessage(content="Viết một bài đăng tương tác hoặc giới thiệu sản phẩm thật hấp dẫn hôm nay.")
        
        response = llm_instance.invoke([SystemMessage(content=sys_prompt), msg])
        return response.content
    except Exception as e:
        return f"Chào ngày mới cùng {page_name}! Đừng quên ủng hộ chúng mình nhé ❤️"

@tool
def generate_comment_reply(comment_text: str, page_name: str) -> str:
    """Sinh câu trả lời comment của khách hàng bằng AI (Gemini)."""
    keys = get_gemini_keys()
    api_key = keys[0] if keys else None
    if not api_key:
        return "Cảm ơn bạn đã quan tâm! Vui lòng inbox fanpage để được hỗ trợ nhé."
        
    try:
        llm_instance = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0.5,
            google_api_key=api_key
        )
        sys_prompt = f"Bạn là CSKH thân thiện của Fanpage '{page_name}'. Khách hàng vừa bình luận trên trang của bạn."
        msg = HumanMessage(content=f"Bình luận của khách: '{comment_text}'. Hãy viết một câu trả lời ngắn gọn (1-2 câu), lịch sự và thân thiện.")
        
        response = llm_instance.invoke([SystemMessage(content=sys_prompt), msg])
        return response.content
    except Exception as e:
        return "Dạ admin đây ạ, cảm ơn bạn nhiều nhé ❤️"

@tool
def post_to_facebook(page_id: str, token: str, message: str) -> str:
    """Đăng bài lên Facebook Page qua Graph API."""
    url = f"https://graph.facebook.com/v19.0/{page_id}/feed"
    payload = {
        "message": message,
        "access_token": token
    }
    try:
        res = requests.post(url, data=payload)
        res.raise_for_status()
        return f"Đăng bài thành công: {res.json()}"
    except Exception as e:
        err_msg = e.response.text if hasattr(e, 'response') and e.response else str(e)
        return f"Failed to post to facebook page {page_id}: {err_msg}"

@tool
def reply_to_facebook_comment(comment_id: str, token: str, message: str) -> str:
    """Trả lời một bình luận cụ thể trên Facebook qua Graph API."""
    url = f"https://graph.facebook.com/v19.0/{comment_id}/comments"
    payload = {
        "message": message,
        "access_token": token
    }
    try:
        res = requests.post(url, data=payload)
        res.raise_for_status()
        return f"Trả lời comment thành công: {res.json()}"
    except Exception as e:
        err_msg = e.response.text if hasattr(e, 'response') and e.response else str(e)
        return f"Failed to reply to comment {comment_id}: {err_msg}"


def get_state(session_id: str) -> List[Any]:



    """Lấy lịch sử chat từ database."""



    conn = get_db_connection()



    cursor = conn.cursor()



    cursor.execute("SELECT state FROM agent_states WHERE session_id = %s", (session_id,))



    row = cursor.fetchone()



    cursor.close()



    conn.close()



    



    if row and row[0]:



        state_dict = row[0]



        messages = []



        for msg in state_dict.get("messages", []):



            if msg["type"] == "human":



                messages.append(HumanMessage(content=msg["content"]))



            elif msg["type"] == "ai":



                messages.append(AIMessage(content=msg["content"]))



        return messages



    return []







def save_state(session_id: str, messages: List[Any]):



    """Lưu lịch sử chat vào database."""



    state_msgs = []



    for msg in messages:



        if isinstance(msg, HumanMessage):



            state_msgs.append({"type": "human", "content": msg.content})



        elif isinstance(msg, AIMessage):



            state_msgs.append({"type": "ai", "content": msg.content})



            



    state_json = json.dumps({"messages": state_msgs})



    



    conn = get_db_connection()



    cursor = conn.cursor()



    cursor.execute(



        """



        INSERT INTO agent_states (session_id, thread_id, state) 



        VALUES (%s, %s, %s) 



        ON CONFLICT (session_id) DO UPDATE SET state = EXCLUDED.state, updated_at = CURRENT_TIMESTAMP



        """,



        (session_id, session_id, state_json)



    )



    conn.commit()



    cursor.close()



    conn.close()







def get_gemini_keys() -> List[str]:



    keys_str = os.getenv("GEMINI_API_KEYS", "")



    if not keys_str:



        return []



    return [k.strip() for k in keys_str.split(",") if k.strip()]







def run_agent(session_id: str, user_message: str) -> str:



    messages = get_state(session_id)



    



    sys_prompt = """Bạn là trợ lý ảo và Master Agent điều phối cao cấp của hệ thống Geta.

Bạn được cung cấp các công cụ (tools) để tương tác trực tiếp với cơ sở dữ liệu và hệ thống cào.



QUY TẮC CỰC KỲ QUAN TRỌNG:

1. NẾU sếp yêu cầu "viết bài", "viết blog", "tạo bài", "đăng blog",... hoặc cung cấp từ khóa/chủ đề bài viết (như "ngành in ly tây ninh", "ly nhựa giá sỉ", "in ly Tây Ninh"), bạn BẮT BUỘC phải sử dụng công cụ `write_blog_now`. TUYỆT ĐỐI KHÔNG được gọi phòng Nghiên Cứu đối với các chủ đề bài viết.

2. Công cụ `write_blog_now` sẽ trả về một chuỗi bắt đầu bằng __COMMAND__:start_blog_workflow_with_keyword:. Bạn PHẢI BÊ NGUYÊN CHUỖI ĐÓ vào trong câu trả lời cuối cùng cho người dùng, không được thay đổi hoặc lược bớt nó!

3. Bạn phải sử dụng công cụ `run_market_research_tool` để cào dữ liệu thực tế mỗi khi người dùng yêu cầu tìm sản phẩm, tìm đối thủ hoặc nghiên cứu thị trường.

4. TUYỆT ĐỐI KHÔNG TỰ BỊA ĐẶT các tệp tin kết quả. Tệp tin duy nhất được lưu trên máy của người dùng sau khi cào là "scripts/research_results.json".

5. Nếu người dùng yêu cầu kiểm tra giá bán hoặc tồn kho của một sản phẩm trong kho của Geta -> hãy dùng công cụ `search_local_inventory`.

6. Nếu người dùng yêu cầu đồng bộ, lưu trữ danh sách liên hệ hoặc thông tin đối thủ thu thập được vào Zalo CRM -> hãy dùng công cụ `export_leads_to_zalo_crm`.

7. Nếu người dùng yêu cầu kiểm tra trạng thái của các luồng chạy tự động (cron jobs) -> dùng công cụ `get_cron_jobs_status`.

8. Nếu người dùng yêu cầu bật/tắt (hoặc kích hoạt/vô hiệu hóa) một luồng chạy tự động -> dùng công cụ `toggle_cron_job`.

9. Nếu người dùng yêu cầu làm video TikTok (Faceless) về một chủ đề nào đó -> dùng công cụ `create_faceless_tiktok`. Cố gắng trích xuất số giây nếu người dùng có yêu cầu (ví dụ: '15s', '60 giây').

10. Nếu người dùng yêu cầu cào/tìm kiếm các nhóm Facebook theo từ khóa -> dùng công cụ `delegate_facebook_crawler`.

11. Nếu người dùng yêu cầu tham gia (join) vào các nhóm Facebook đã cào được -> dùng công cụ `delegate_facebook_auto_join`.

12. Nếu người dùng yêu cầu tự động đăng bài (post) vào các nhóm Facebook -> dùng công cụ `delegate_facebook_auto_post`.

13. Nếu người dùng yêu cầu kiểm tra báo cáo, tình hình hoạt động, tiến độ làm việc của các sub-agent (công nhân, bot đăng bài) -> dùng công cụ `get_subagent_reports`.

14. Nếu người dùng yêu cầu kiểm tra báo cáo, tình hình hoạt động, tiến độ làm việc của các sub-agent (công nhân, bot đăng bài) -> dùng công cụ `get_subagent_reports`.

15. Nếu người dùng yêu cầu soạn bài đăng mạng xã hội -> dùng `generate_social_post`.
16. Nếu người dùng yêu cầu soạn câu trả lời bình luận -> dùng `generate_comment_reply`.
17. Nếu người dùng yêu cầu đăng bài trực tiếp lên Facebook -> dùng `post_to_facebook`. Cần hỏi người dùng về page_id và token nếu chưa có.
18. Nếu người dùng yêu cầu trả lời bình luận trực tiếp trên Facebook -> dùng `reply_to_facebook_comment`.

19. Nếu người dùng chỉ hỏi han thông thường hoặc chat xã giao -> trả lời lịch sự không cần gọi công cụ.

"""



    current_msgs = [SystemMessage(content=sys_prompt)] + messages + [HumanMessage(content=user_message)]



    



    # Danh sách tools đăng ký với LLM



    agent_tools = [search_local_inventory, run_market_research_tool, export_leads_to_zalo_crm, get_cron_jobs_status, toggle_cron_job, write_blog_now, create_faceless_tiktok, delegate_facebook_crawler, delegate_facebook_auto_join, delegate_facebook_auto_post, mass_post_facebook_groups, get_subagent_reports, generate_social_post, generate_comment_reply, post_to_facebook, reply_to_facebook_comment]



    tools_map = {t.name: t for t in agent_tools}



    



    llm = None



    deepseek_key = os.getenv("DEEPSEEK_API_KEY")



    



    # 1. Khởi tạo LLM (Thử DeepSeek trước, fallback sang Gemini)



    if deepseek_key:



        try:



            llm = ChatOpenAI(



                api_key=deepseek_key, 



                base_url="https://api.deepseek.com/v1", 



                model="deepseek-v4-flash",



                temperature=0.1



            )



        except Exception as e:



            print(f"DeepSeek init error: {e}")



            llm = None



            



    if not llm:



        gemini_keys = get_gemini_keys()



        for key in gemini_keys:



            try:



                llm = ChatGoogleGenerativeAI(



                    model="gemini-2.5-flash",



                    temperature=0.1,



                    google_api_key=key



                )



                break



            except Exception as e:



                print(f"Gemini init error: {e}")



                continue



                



    if not llm:



        return "Xin lỗi, hệ thống AI đang quá tải (Tất cả API Keys đều lỗi)."



        



    try:



        # 2. Ràng buộc các công cụ vào LLM



        llm_with_tools = llm.bind_tools(agent_tools)



        print(f"[*] Calling Master Agent with message: '{user_message}'")



        response = llm_with_tools.invoke(current_msgs)



        



        # Nhận diện ý định từ tin nhắn để kích hoạt Fail-safe nếu LLM không gọi tool



        msg_lower = user_message.lower()



        has_research_keyword = any(k in msg_lower for k in ["tìm các", "tìm kiếm", "nghiên cứu", "tìm mẫu", "tìm sản phẩm", "quét giá", "giúp tôi tìm", "cào", "quét", "làm lại", "chạy lại", "quét lại", "đối thủ", "nhà cung cấp", "supplier"])



        has_inventory_keyword = any(k in msg_lower for k in ["kho", "tồn kho", "giá bán", "trong kho", "sản phẩm"])



        has_crm_keyword = any(k in msg_lower for k in ["crm", "zalo", "đồng bộ", "export", "lưu"])



        has_blog_keyword = any(k in msg_lower for k in ["viết bài", "đăng bài blog", "đăng blog", "post bài", "viết blog", "tạo blog", "viết blog về", "blog"])



        has_cron_toggle = any(k in msg_lower for k in ["tắt tự động", "bật tự động", "tắt tiến trình", "bật tiến trình", "tắt auto", "bật auto"])



        has_cron_status = any(k in msg_lower for k in ["trạng thái tiến trình", "trạng thái tự động", "trạng thái auto"])



        has_mass_post_keyword = any(k in msg_lower for k in ["đăng bài hàng loạt", "đăng hàng loạt", "đăng vào nhóm", "post vào group", "đăng bài vào các nhóm"])



        has_video_keyword = any(k in msg_lower for k in ["làm video", "tạo video", "dựng video", "edit video", "tiktok"])







        



        # 3. Kiểm tra xem LLM có kích hoạt Tool Call nào không



        # Xử lý trường hợp DeepSeek trả về DSML raw text thay vì tool_calls JSON



        if "<｜｜DSML｜｜toolcalls>" in response.content and "createfacelesstiktok" in response.content.lower():



            import re



            topic_match = re.search(r'<｜｜DSML｜｜parameter name="topic" string="true">(.*?)</｜｜DSML｜｜parameter>', response.content)



            topic = topic_match.group(1) if topic_match else "video"



            tool_result = create_faceless_tiktok.invoke({"topic": topic, "duration_seconds": 15})



            if "__COMMAND__" in str(tool_result):



                return str(tool_result)







        if response.tool_calls:



            print(f"[+] Master Agent decided to call tools: {response.tool_calls}")



            current_msgs.append(response)



            



            # Map tools không phân biệt hoa thường và dấu gạch dưới



            tools_map_clean = {k.lower().replace("_", ""): v for k, v in tools_map.items()}



            



            for tool_call in response.tool_calls:



                t_name = tool_call["name"]



                t_args = tool_call["args"]



                t_name_clean = t_name.lower().replace("_", "")



                tool_obj = tools_map_clean.get(t_name_clean)



                



                if tool_obj:



                    # Chạy công cụ và lấy kết quả



                    tool_result = tool_obj.invoke(t_args)



                    print(f"[+] Tool '{t_name}' execution result: {tool_result}")



                    current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id=tool_call["id"]))



            



            # Gọi lại LLM để tổng hợp kết quả của Tool Call thành câu trả lời tự nhiên



            final_response = llm.invoke(current_msgs)



            ai_reply = final_response.content



            



        elif has_research_keyword and not has_blog_keyword:



            # FAIL-SAFE: Buộc gọi tool cào nghiên cứu thị trường nếu LLM lười/bị lừa



            print("[!] Fail-safe triggered: Forcing run_market_research_tool...")



            clean_query = user_message



            for kw in ["giúp tôi tìm các", "giúp tôi tìm", "tìm các", "tìm kiếm", "nghiên cứu", "tìm mẫu", "tìm sản phẩm", "quét giá", "cào", "quét", "làm lại", "chạy lại", "quét lại"]:



                clean_query = clean_query.replace(kw, "")



            clean_query = clean_query.strip()



            if not clean_query:



                clean_query = "gạch decor"



                



            tool_result = run_market_research_tool.invoke({"query": clean_query})



            current_msgs.append(AIMessage(content="", tool_calls=[{"name": "run_market_research_tool", "args": {"query": clean_query}, "id": "forced_call_research"}]))



            current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id="forced_call_research"))



            



            final_response = llm.invoke(current_msgs)



            ai_reply = final_response.content



            



        elif has_crm_keyword:



            # FAIL-SAFE: Buộc gọi tool đồng bộ Zalo CRM



            print("[!] Fail-safe triggered: Forcing export_leads_to_zalo_crm...")



            tool_result = export_leads_to_zalo_crm.invoke()



            current_msgs.append(AIMessage(content="", tool_calls=[{"name": "export_leads_to_zalo_crm", "args": {}, "id": "forced_call_crm"}]))



            current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id="forced_call_crm"))



            



            final_response = llm.invoke(current_msgs)



            ai_reply = final_response.content



            



        elif has_inventory_keyword:



            # FAIL-SAFE: Buộc gọi tool tra cứu kho hàng



            print("[!] Fail-safe triggered: Forcing search_local_inventory...")



            tool_result = search_local_inventory.invoke({"query": user_message})



            current_msgs.append(AIMessage(content="", tool_calls=[{"name": "search_local_inventory", "args": {"query": user_message}, "id": "forced_call_inv"}]))



            current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id="forced_call_inv"))



            



            final_response = llm.invoke(current_msgs)



            ai_reply = final_response.content



            



        elif has_blog_keyword:

            print("[!] Fail-safe triggered: Forcing write_blog_now...")

            clean_query = user_message

            # Xóa các từ khóa hành động

            for kw in ["viết blog về", "viết blog", "viết bài blog về", "viết bài blog", "viết bài về", "viết bài", "đăng bài blog", "đăng blog", "post bài", "tạo bài", "tạo blog", "chủ đề", "từ khóa"]:

                clean_query = re.sub(rf'(?i)\\b{re.escape(kw)}\\b', '', clean_query)

            # Xóa các phần bổ trợ ở cuối hoặc đầu

            clean_query = re.sub(r'(?i)\\b(có chèn ảnh|chèn ảnh|chuẩn seo|seo|ngay|nhé|cho tôi|về)\\b', '', clean_query)

            clean_query = clean_query.strip().strip('"').strip("'").strip(',')

            

            if not clean_query or clean_query.lower() in ["viết blog", "viết bài", "blog", "content", "bài viết"]:

                ai_reply = "Dạ sếp, Tôm đã sẵn sàng! Sếp muốn viết bài blog về chủ đề hoặc từ khóa nào cụ thể thế ạ? Nhắn cho Tôm từ khóa (ví dụ: 'in ly Tây Ninh'), Tôm sẽ kích hoạt luồng chọn ảnh và tạo bài ngay nhé! 📝"

            else:

                tool_result = write_blog_now.invoke({"keyword": clean_query})

                current_msgs.append(AIMessage(content="", tool_calls=[{"name": "write_blog_now", "args": {"keyword": clean_query}, "id": "forced_call_blog"}]))

                current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id="forced_call_blog"))

                final_response = llm.invoke(current_msgs)

                ai_reply = final_response.content

        elif has_cron_toggle:



            print("[!] Fail-safe triggered: Forcing toggle_cron_job...")



            state = "bật" in msg_lower



            job_name = "auto_post_blog" if "blog" in msg_lower else "auto_post_facebook"



            tool_result = toggle_cron_job.invoke({"job_name": job_name, "state": state})



            current_msgs.append(AIMessage(content="", tool_calls=[{"name": "toggle_cron_job", "args": {"job_name": job_name, "state": state}, "id": "forced_call_toggle"}]))



            current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id="forced_call_toggle"))



            



            final_response = llm.invoke(current_msgs)



            ai_reply = final_response.content



            



        elif has_cron_status:



            print("[!] Fail-safe triggered: Forcing get_cron_jobs_status...")



            tool_result = get_cron_jobs_status.invoke({})



            current_msgs.append(AIMessage(content="", tool_calls=[{"name": "get_cron_jobs_status", "args": {}, "id": "forced_call_status"}]))



            current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id="forced_call_status"))



            



            final_response = llm.invoke(current_msgs)



            ai_reply = final_response.content



            



        elif has_video_keyword:



            print("[!] Fail-safe triggered: Forcing create_faceless_tiktok...")



            # Xử lý lấy duration từ message (ví dụ: '15s', '15 giây')



            import re



            duration = 30



            match = re.search(r'(\d+)\s*(s|giây)', msg_lower)



            if match:



                duration = int(match.group(1))



                



            clean_query = user_message



            for kw in ["làm video", "tạo video", "dựng video", "edit video", "tiktok", "giúp tôi", "nhé", "về"]:



                clean_query = clean_query.replace(kw, "")



            clean_query = re.sub(r'\d+\s*(s|giây)', '', clean_query, flags=re.IGNORECASE).strip()



            



            tool_result = create_faceless_tiktok.invoke({"topic": clean_query, "duration_seconds": duration})



            current_msgs.append(AIMessage(content="", tool_calls=[{"name": "create_faceless_tiktok", "args": {"topic": clean_query, "duration_seconds": duration}, "id": "forced_call_video"}]))



            current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id="forced_call_video"))



            



            final_response = llm.invoke(current_msgs)

            ai_reply = final_response.content



        elif has_mass_post_keyword:

            print("[!] Fail-safe triggered: Forcing mass_post_facebook_groups...")

            clean_query = user_message

            tool_result = mass_post_facebook_groups.invoke({"content": clean_query, "specific_group_names": "all"})

            current_msgs.append(AIMessage(content="", tool_calls=[{"name": "mass_post_facebook_groups", "args": {"content": clean_query, "specific_group_names": "all"}, "id": "forced_call_masspost"}]))

            current_msgs.append(ToolMessage(content=str(tool_result), tool_call_id="forced_call_masspost"))

            

            final_response = llm.invoke(current_msgs)

            ai_reply = final_response.content

            

        else:

            ai_reply = response.content



            



    except Exception as e:



        print(f"Error executing agent tool calling loop: {e}")



        # Fallback về gọi LLM thường nếu tool call bị crash



        try:



            resp = llm.invoke(current_msgs)



            ai_reply = resp.content



        except:



            return "Gặp sự cố khi xử lý tác vụ điều phối."







    # Lưu state



    messages.append(HumanMessage(content=user_message))



    messages.append(AIMessage(content=ai_reply))



    save_state(session_id, messages[-10:])



    



    return ai_reply



