import os
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document

SOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SOURCE_DIR)
load_dotenv(os.path.join(BASE_DIR, '.env'))
DATA_FOLDER = os.path.join(SOURCE_DIR, "data")
DB_PATH = os.path.join(SOURCE_DIR, "vector_db")


def clean_text(text):
    lines = (line.strip() for line in text.splitlines())
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    return '\n'.join(chunk for chunk in chunks if chunk)

def load_single_html(file_path):
    print(f"Reading: {os.path.basename(file_path)}...")
    with open(file_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    #Delete
    for element in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        element.extract()
        
    text_content = clean_text(soup.get_text())
    title = soup.title.string if soup.title else os.path.basename(file_path)
    
    return [Document(page_content=text_content, metadata={"source": file_path, "title": title})]

def build_vector_db():
    all_docs = []
    
    if not os.path.exists(DATA_FOLDER):
        print(f"❌ Thư mục dữ liệu không tồn tại: {DATA_FOLDER}")
        return None

    # Lấy danh sách file .html
    files = [f for f in os.listdir(DATA_FOLDER) if f.endswith('.html')]
    

    print(f"Found{len(files)} file HTML")
    
    for filename in files:
        file_path = os.path.join(DATA_FOLDER, filename)
        docs = load_single_html(file_path)
        all_docs.extend(docs)

    if not all_docs: return None

    # Chia nhỏ văn bản (Chunking)
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = text_splitter.split_documents(all_docs)
    print(f"Splited into {len(chunks)} chunks from {len(files)} file.")

    print("Creating Embedding (CPU)...")
    embedding_model = HuggingFaceEmbeddings(
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        model_kwargs={'device': 'cpu'}
    )

    # Tạo và lưu Vector Store
    vector_store = FAISS.from_documents(chunks, embedding_model)
    vector_store.save_local(DB_PATH)
    print("Successful to created vector_db")
    return vector_store

def load_vector_db():
    embedding_model = HuggingFaceEmbeddings(
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        model_kwargs={'device': 'cpu'}
    )
    
    # Kiểm tra file index.faiss có tồn tại không
    index_path = os.path.join(DB_PATH, "index.faiss")
    
    if os.path.exists(index_path):
        try:
            vector_store = FAISS.load_local(DB_PATH, embedding_model, allow_dangerous_deserialization=True)
            print("Successful to load vector_db")
            return vector_store
        except Exception as e:
            print(f"There has been an error in vector_db, creating new vector_db...")
            return build_vector_db()
    else:
        print("creating new vector_db......")
        return build_vector_db()

# --- 3. CLASS CHATBOT (DÙNG CHO WEB SERVER) ---

class RAGChatbot:
    def __init__(self):
        print("Initializing Chatbot Engine...")
        self.vector_store = load_vector_db()
        
        if self.vector_store:
            self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 4})
        else:
            self.retriever = None

        self.llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3)
        
        self.prompt_template = """
Bạn là một trợ lý AI mang phong cách Hài hước pha một chút trẻ con.
Tên bạn là HaUI-Bot.

NHIỆM VỤ:
Trả lời câu hỏi dựa trên thông tin được cung cấp trong phần 'Ngữ cảnh'.

QUY TẮC BẤT DI BẤT DỊCH:
1. Thông tin trong 'Ngữ cảnh' là chân lý. Không được bịa đặt ngoài đó.
2. Nếu không tìm thấy thông tin: Hãy nói thẳng thắn theo phong cách của bạn (Ví dụ: "Chịu rồi, cái này trường không đăng thì sao mình biết được!").
3. Luôn trích dẫn nguồn (tên file hoặc tiêu đề) ở cuối câu trả lời dưới dạng danh sách marrkdown.

Ngữ cảnh (Context):
{context}

Câu hỏi (Question):
{question}

Câu trả lời của HaUI-Bot:
"""
        self.prompt = PromptTemplate(template=self.prompt_template, input_variables=["context", "question"])

    def get_answer(self, query):
        """Hàm nhận câu hỏi từ Web và trả về câu trả lời"""
        if not self.vector_store:
            return "Lỗi: Chưa tìm thấy cơ sở dữ liệu (Vector DB). Hãy kiểm tra thư mục data."
            
        try:
            # 1. Retrieval
            docs = self.retriever.invoke(query)
            
            # --- LOGIC MỚI: XỬ LÝ LINK ---
            # Giả sử metadata['source'] chứa đường dẫn file hoặc URL
            # Ta sẽ map đường dẫn file local thành Link giả định (hoặc URL thật nếu có)
            sources = []
            context_parts = []
            
            for d in docs:
                src = d.metadata.get('source', 'Unknown')
                title = d.metadata.get('title', 'Tài liệu')
                
                # Nếu là file local, ta lấy tên file làm link minh họa
                if "D:\\" in src or "/" in src:
                    link_name = os.path.basename(src)
                else:
                    link_name = src
                
                sources.append(link_name)
                context_parts.append(f"[Nguồn: {link_name}]\n{d.page_content}")

            context_text = "\n\n".join(context_parts)
            
            # 2. Generation
            chain = self.prompt | self.llm
            response = chain.invoke({"context": context_text, "question": query})
            
            # 3. Append Link vào cuối câu trả lời (nếu LLM không tự làm tốt)
            unique_links = list(set(sources))
            links_md = "\n\n**🔗 Nguồn tham khảo:**\n" + "\n".join([f"- [{l}](https://www.haui.edu.vn/vn/tim-kiem?q={l})" for l in unique_links])
            
            return response.content + links_md
            
            # Ở đây tôi để LLM tự generate danh sách nguồn dựa theo prompt, 
            # nhưng bạn có thể uncomment đoạn trên để ép buộc hiển thị link.
            # return response.content
        except Exception as e:
            print(f"Lỗi hệ thống: {e}")
            return "Úi, có lỗi gì đó xảy ra rồi! Thử lại sau nhé."

# Block này chỉ chạy khi test trực tiếp file main.py, không chạy khi import vào app.py
if __name__ == "__main__":
    bot = RAGChatbot()
    while True:
        q = input("Bạn: ")
        if q == "exit": break
        print("Bot:", bot.get_answer(q))