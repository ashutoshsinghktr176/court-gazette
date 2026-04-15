from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal, engine
import models
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from auth import create_token
from jose import jwt, JWTError

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# DB
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# LOGIN (hardcoded admin)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

class Login(BaseModel):
    username: str
    password: str

@app.post("/login")
def login(data: Login):
    if data.username == ADMIN_USERNAME and data.password == ADMIN_PASSWORD:
        token = create_token({"sub": data.username})
        return {"access_token": token}
    raise HTTPException(status_code=401, detail="Invalid credentials")

# AUTH CHECK
SECRET_KEY = "mysecretkey"
ALGORITHM = "HS256"

def verify_token(token: str):
    try:
        jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=403, detail="Invalid token")

# BLOG MODEL
class BlogCreate(BaseModel):
    title: str
    content: str

# PUBLIC
@app.get("/blogs")
def get_blogs(db: Session = Depends(get_db)):
    return db.query(models.Blog).all()

# PROTECTED ROUTES
@app.post("/add-blog")
def add_blog(blog: BlogCreate, token: str, db: Session = Depends(get_db)):
    verify_token(token)
    new_blog = models.Blog(title=blog.title, content=blog.content)
    db.add(new_blog)
    db.commit()
    return {"msg": "added"}

@app.delete("/delete-blog/{id}")
def delete_blog(id: int, token: str, db: Session = Depends(get_db)):
    verify_token(token)
    blog = db.query(models.Blog).filter(models.Blog.id == id).first()
    if blog:
        db.delete(blog)
        db.commit()
    return {"msg": "deleted"}

@app.put("/update-blog/{id}")
def update_blog(id: int, blog: BlogCreate, token: str, db: Session = Depends(get_db)):
    verify_token(token)
    db_blog = db.query(models.Blog).filter(models.Blog.id == id).first()
    if db_blog:
        db_blog.title = blog.title
        db_blog.content = blog.content
        db.commit()
    return {"msg": "updated"}