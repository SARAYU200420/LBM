import sqlite3
from tkinter import *
from tkinter import ttk, messagebox
from datetime import datetime, timedelta

DB='library.db'

conn=sqlite3.connect(DB)
c=conn.cursor()

c.execute('CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY,password TEXT,role TEXT)')
c.execute('CREATE TABLE IF NOT EXISTS books(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,author TEXT,serial TEXT,status TEXT)')
c.execute('CREATE TABLE IF NOT EXISTS issues(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,author TEXT,serial TEXT,user TEXT,issue_date TEXT,return_date TEXT,returned INTEGER DEFAULT 0,fine REAL DEFAULT 0)')
c.execute("INSERT OR IGNORE INTO users VALUES('admin','admin123','admin')")
c.execute("INSERT OR IGNORE INTO users VALUES('user','user123','user')")
conn.commit()

class App:
    def __init__(self,root):
        self.root=root
        self.root.title('Library Management System')
        self.root.geometry('900x600')
        self.login()

    def clear(self):
        for w in self.root.winfo_children(): w.destroy()

    def login(self):
        self.clear()
        Label(self.root,text='Library Management System',font=('Arial',20,'bold')).pack(pady=20)
        Label(self.root,text='Username').pack(); u=Entry(self.root); u.pack()
        Label(self.root,text='Password').pack(); p=Entry(self.root,show='*'); p.pack()
        role=StringVar(value='user')
        Radiobutton(self.root,text='Admin',variable=role,value='admin').pack()
        Radiobutton(self.root,text='User',variable=role,value='user').pack()
        def do_login():
            row=c.execute('select * from users where username=? and password=? and role=?',(u.get(),p.get(),role.get())).fetchone()
            if row:
                self.user=u.get(); self.role=role.get(); self.home()
            else: messagebox.showerror('Error','Invalid login')
        Button(self.root,text='Login',command=do_login).pack(pady=10)

    def home(self):
        self.clear()
        Label(self.root,text=f'{self.role.title()} Home',font=('Arial',18,'bold')).pack(pady=10)
        Button(self.root,text='Search Book',width=25,command=self.search).pack(pady=5)
        Button(self.root,text='Return Book',width=25,command=self.return_book).pack(pady=5)
        Button(self.root,text='Reports',width=25,command=self.reports).pack(pady=5)
        if self.role=='admin':
            Button(self.root,text='Add Book',width=25,command=self.add_book).pack(pady=5)
        Button(self.root,text='Logout',width=25,command=self.login).pack(pady=5)

    def add_book(self):
        self.clear()
        Label(self.root,text='Add Book').pack()
        vals={}
        for f in ['Title','Author','Serial']:
            Label(self.root,text=f).pack(); e=Entry(self.root); e.pack(); vals[f]=e
        def save():
            c.execute('insert into books(title,author,serial,status) values(?,?,?,?)',(vals['Title'].get(),vals['Author'].get(),vals['Serial'].get(),'Available'))
            conn.commit(); messagebox.showinfo('Saved','Book added'); self.home()
        Button(self.root,text='Save',command=save).pack(); Button(self.root,text='Back',command=self.home).pack()

    def search(self):
        self.clear(); Label(self.root,text='Book Available').pack()
        q=Entry(self.root); q.pack()
        tree=ttk.Treeview(self.root,columns=('id','title','author','serial','status'),show='headings')
        for i in ('id','title','author','serial','status'): tree.heading(i,text=i)
        tree.pack(fill='both',expand=True)
        def run():
            for x in tree.get_children(): tree.delete(x)
            rows=c.execute("select * from books where title like ? or author like ?",('%'+q.get()+'%','%'+q.get()+'%')).fetchall()
            for r in rows: tree.insert('',END,values=r)
        def issue():
            sel=tree.selection()
            if not sel: return messagebox.showerror('Error','Select a book')
            vals=tree.item(sel[0])['values']; self.issue_book(vals)
        Button(self.root,text='Search',command=run).pack(); Button(self.root,text='Issue Selected',command=issue).pack(); Button(self.root,text='Back',command=self.home).pack()

    def issue_book(self,book):
        bid,title,author,serial,status=book
        if status!='Available': return messagebox.showerror('Error','Book not available')
        issue=str(datetime.today().date())
        ret=str((datetime.today()+timedelta(days=15)).date())
        c.execute('insert into issues(title,author,serial,user,issue_date,return_date) values(?,?,?,?,?,?)',(title,author,serial,self.user,issue,ret))
        c.execute('update books set status=? where id=?',('Issued',bid))
        conn.commit(); messagebox.showinfo('Issued',f'Return by {ret}'); self.home()

    def return_book(self):
        self.clear(); Label(self.root,text='Return Book').pack()
        ser=Entry(self.root); ser.pack()
        def find():
            row=c.execute('select id,title,return_date from issues where serial=? and returned=0',(ser.get(),)).fetchone()
            if not row: return messagebox.showerror('Error','Issue not found')
            iid,title,rd=row
            due=datetime.fromisoformat(rd).date(); today=datetime.today().date()
            fine=max((today-due).days,0)*5
            if fine>0:
                ok=messagebox.askyesno('Fine',f'Fine Rs.{fine}. Mark as paid?')
                if not ok: return
            c.execute('update issues set returned=1,fine=? where id=?',(fine,iid))
            c.execute('update books set status=? where serial=?',('Available',ser.get()))
            conn.commit(); messagebox.showinfo('Done','Book returned'); self.home()
        Button(self.root,text='Confirm',command=find).pack(); Button(self.root,text='Back',command=self.home).pack()

    def reports(self):
        self.clear(); Label(self.root,text='Reports').pack()
        txt=Text(self.root,width=100,height=30); txt.pack()
        txt.insert(END,'Available Books\n')
        for r in c.execute("select title,author from books where status='Available'"): txt.insert(END,str(r)+'\n')
        txt.insert(END,'\nActive Issues\n')
        for r in c.execute("select title,user,return_date from issues where returned=0"): txt.insert(END,str(r)+'\n')
        Button(self.root,text='Back',command=self.home).pack()

root=Tk(); App(root); root.mainloop()
