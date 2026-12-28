from datetime import date
import nh3
from flask import Flask, abort, render_template, redirect, url_for, flash, request
from flask_bootstrap import Bootstrap5
from flask_ckeditor import CKEditor
from typing import List
from flask_login import UserMixin, login_user, LoginManager, current_user, logout_user, login_required
from flask_wtf.csrf import CSRFProtect
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import relationship, DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Text, ForeignKey
from functools import wraps
import hashlib
import os
import uuid
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import smtplib
from email.message import EmailMessage
from werkzeug.security import generate_password_hash, check_password_hash
# Import your forms from the forms.py
from forms import CreatePostForm, RegisterForm,LoginForm,CommentForm
load_dotenv()
MY_EMAIL = os.environ.get("MY_EMAIL")
MY_EMAIL_APP_PASSWORD = os.environ.get("MY_EMAIL_APP_PASSWORD")

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY")
ckeditor = CKEditor(app)
# Checks a secret token on every POST, so other websites can't send requests (like deleting a comment) pretending to be you
csrf = CSRFProtect(app)
Bootstrap5(app)

# TODO: Configure Flask-Login
login_manager=LoginManager()
login_manager.init_app(app)
login_manager.login_view='login'

# CREATE DATABASE
class Base(DeclarativeBase):
    pass
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///posts.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)

# ---------- IMAGE UPLOADS ----------
# Uploaded cover pictures are saved in static/uploads, so Flask serves them like any other static file
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
# Flask refuses any request bigger than this (the form itself allows pictures up to 5 MB)
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)   # create the folder if it isn't there


# CONFIGURE TABLES
class BlogPost(db.Model):
    __tablename__ = "blog_posts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    subtitle: Mapped[str] = mapped_column(String(250), nullable=False)
    date: Mapped[str] = mapped_column(String(250), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    #there's no need to defin author here as a column, because the author is just the user in the User table
    #So we can use a relationship to get that info from the User table instead.
        # author: Mapped[str] = mapped_column(String(250), nullable=False)
    img_url: Mapped[str] = mapped_column(String(250), nullable=False)

    # Using python shortcut to get the particular customer who made a blog(not an actual column)
    # This will be called author now, we will equate this to current user in the add_blog method
    author: Mapped["User"] = relationship(back_populates='blogs')

    #Defining a foreign key column, that links up with the User table id
    author_id:Mapped[int]=mapped_column(ForeignKey("users.id")) # [table].[table_primarykey set]

    # cascade: when a post is deleted, its comments are deleted with it
    # (otherwise they'd be left pointing at a post that no longer exists, and blog_id can't be empty)
    comments:Mapped[List["Comment"]]=relationship(back_populates='particular_blog', cascade="all, delete-orphan")

    # True if this user is allowed to edit/delete this post: its author, or the admin (user 1).
    # Works in Python (post.can_be_managed_by(current_user)) and in Jinja templates.
    def can_be_managed_by(self, user):
        return user.is_authenticated and (user.id == self.author_id or user.id == 1)


# TODO: Create a User table for all your registered users.
#UserMixin, used to read the current id of the user, which is then passed to the load user below, to get the user's information
class User(db.Model, UserMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str]=mapped_column(String(250), nullable=False)
    email: Mapped[str]=mapped_column(String(250), nullable=False, unique=True)
    #Doesn't have to be unique, it's not normally the case, its the username or email that has to be
    #Then again salting can make the same passwords two users typed different, before it being hashed, giving rise to a unique one.
    password: Mapped[str]=mapped_column(String(250), nullable=False)


    blogs: Mapped[List["BlogPost"]]=relationship(back_populates='author')

    comments_made_by_user: Mapped[List["Comment"]] = relationship(back_populates='particular_user')

    # Gravatar profile picture, built from the user's email.
    # The email is cleaned (strip + lower) and hashed, so the real email never shows in the URL.
    # d=identicon gives a generated pattern for emails that don't have a Gravatar account.
    def avatar(self, size=100):
        email_hash = hashlib.md5(self.email.strip().lower().encode("utf-8")).hexdigest()
        return f"https://www.gravatar.com/avatar/{email_hash}?s={size}&d=identicon"



#A relationship with User will be established to know who gave the comment
#Another relationship with blog_posts will be established to know which blog the comment belongs to
class Comment(db.Model):
    __tablename__ = "comments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str]=mapped_column(Text, nullable=False)

    author_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
    blog_id:Mapped[int]=mapped_column(ForeignKey("blog_posts.id"))

    particular_user: Mapped["User"] = relationship(back_populates="comments_made_by_user")
    particular_blog: Mapped["BlogPost"]= relationship(back_populates='comments')


with app.app_context():
    db.create_all()


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)
# TODO: Use Werkzeug to hash the user's password when creating a new user.
@app.route('/register', methods=["GET", "POST"])
def register():
    registry_form=RegisterForm()

    if registry_form.validate_on_submit():
        name=registry_form.name.data

        #Generally not good practice to store plain text passwords like this, just hash it immediately
        # password = request.form.get("password")


        email = registry_form.email.data

        if db.session.execute(db.select(User).where(User.email == email)).scalar():
            flash("Email already registered")
            return redirect(url_for("login"))


        new_user = User(name=name, email=email, password=generate_password_hash(registry_form.password.data))
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        flash(f"Welcome, {new_user.name}! Your account is ready.")
        return redirect(url_for("get_all_posts"))


    return render_template("register.html", form=registry_form)





# TODO: Retrieve a user from the database based on their email. 
@app.route('/login', methods=["GET", "POST"])
def login():
    login_form=LoginForm()

    if login_form.validate_on_submit():

        #Unique identifier the user typed in, email that is
        user=db.session.execute(db.select(User).where(User.email==login_form.email.data)).scalar()


        if not user:
            flash("Invalid Email")
        elif not check_password_hash(user.password, login_form.password.data):
            flash("Invalid Password")
        else:
            login_user(user)
            flash(f"Welcome back, {user.name}!")
            return redirect(url_for("get_all_posts"))



    return render_template("login.html", form=login_form)


@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('get_all_posts'))


@app.route('/')
def get_all_posts():
    result = db.session.execute(db.select(BlogPost).order_by(BlogPost.id.desc())) #Use the most recent id
    posts = result.scalars().all()
    return render_template("index.html", all_posts=posts)


# @wraps(func) keeps the original function's name.
# Without it, @admin_only basically does add_new_post = decorator,
# cause decorator is what gets returned, so it becomes that function's new name.
# Put it on a bunch of routes and they'd all be called "decorator",
# and Flask throws an error cause the route names clash.

def admin_only(func):
    @wraps(func)
    def decorator(*args, **kwargs):
        if not current_user.is_authenticated:
            abort(401)

        elif current_user.id!=1:
            abort(403)
        else:
            return func(*args, **kwargs)
    return decorator


# TODO: Allow logged-in users to comment on posts
@app.route("/post/<int:post_id>", methods=["GET", "POST"])
def show_post(post_id):
    form=CommentForm()
    requested_post = db.get_or_404(BlogPost, post_id)



    if form.validate_on_submit():
        if not current_user.is_authenticated:
            flash("Please login first")
            return redirect(url_for("login"))
        text_comment=form.comment.data
        new_comment=Comment(
           text= form.comment.data,
           particular_user= current_user,
           particular_blog=requested_post


        )
        db.session.add(new_comment)
        db.session.commit()
        return redirect(url_for("show_post", post_id=post_id))


    return render_template("post.html", post=requested_post,form=form)


# Lets a user delete their own comment.
# POST only (from a small form with a csrf token), so a plain link or another site can't trigger it.
@app.route("/delete-comment/<int:comment_id>", methods=["POST"])
@login_required
def delete_comment(comment_id):
    comment = db.get_or_404(Comment, comment_id)

    # Only the person who wrote the comment can delete it
    if comment.author_id != current_user.id:
        abort(403)

    post_id = comment.blog_id      # remember which post to go back to before deleting
    db.session.delete(comment)
    db.session.commit()
    flash("Comment deleted")
    return redirect(url_for("show_post", post_id=post_id))


# Lets a user edit their own comment.
# The edit box lives on the post page (hidden until you press Edit) and sends the new text here.
@app.route("/edit-comment/<int:comment_id>", methods=["POST"])
@login_required
def edit_comment(comment_id):
    comment = db.get_or_404(Comment, comment_id)

    # Same rule as deleting: only the person who wrote the comment can edit it
    if comment.author_id != current_user.id:
        abort(403)

    # "text" is the name="text" of the textarea in the edit form in post.html
    new_text = request.form.get("text", "").strip()
    if not new_text:
        flash("A comment can't be empty. Delete it instead if you want it gone.")
    elif len(new_text) > 500:      # the text column is String(500)
        flash("That comment is too long (500 characters max).")
    else:
        comment.text = new_text
        db.session.commit()
        flash("Comment updated")

    # _anchor adds #comment-5 to the URL, so the page scrolls back to that comment
    return redirect(url_for("show_post", post_id=comment.blog_id, _anchor=f"comment-{comment.id}"))


# TODO: Use a decorator so only an admin user can create a new post
# Any logged-in user can now create a post (not only the admin).
# login_required sends logged-out users to the login page (login_manager.login_view).
@app.route("/new-post", methods=["GET", "POST"])
@login_required
def add_new_post():

    form = CreatePostForm()

    if form.validate_on_submit():
                # A new post needs a picture
                if not form.image.data:
                    flash("Please choose a cover image for your post.")
                    return render_template("make-post.html", form=form)

                # Titles must be unique (title is unique=True in BlogPost). Check BEFORE saving,
                # otherwise the database refuses the post and the visitor gets a 500 error.
                # .strip() removes accidental spaces at the start/end ("Kwaku the Traveller ").
                title = form.title.data.strip()
                if db.session.execute(db.select(BlogPost).where(BlogPost.title == title)).scalar():
                    flash("There's already a post with that title. Please choose a different one.")
                    return render_template("make-post.html", form=form)

                new_post = BlogPost(
                title=title,
                subtitle=form.subtitle.data,
                body=nh3.clean(form.body.data),
                # OLD: the link typed into the form
                # img_url=form.img_url.data,
                # NEW: save the uploaded picture and store its URL (e.g. /static/uploads/3f9c....jpg)
                img_url=save_uploaded_image(form.image.data),

                # author is a relationship to User (users table).
                # SQLAlchemy finds the column in blog_posts with a ForeignKey to users, which is author_id,
                # and uses it for this relationship. So author=current_user stores current_user.id in author_id.
                author=current_user,

                #No need for this then, cause the relationship handles the population of author id
                    # author_id=current_user.id,
                date=date.today().strftime("%B %d, %Y")
            )
                db.session.add(new_post)
                db.session.commit()
                return redirect(url_for("get_all_posts"))
    return render_template("make-post.html", form=form)


# Authors can edit their own posts (the admin can edit any post)
@app.route("/edit-post/<int:post_id>", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = db.get_or_404(BlogPost, post_id)
    if not post.can_be_managed_by(current_user):
        abort(403)
    edit_form = CreatePostForm(
        title=post.title,
        subtitle=post.subtitle,
        # OLD: pre-fill the image link box
        # img_url=post.img_url,
        body=post.body
    )
    if edit_form.validate_on_submit():
        # Same unique-title check as new posts, but ignore this post itself
        title = edit_form.title.data.strip()
        same_title = db.session.execute(
            db.select(BlogPost).where(BlogPost.title == title, BlogPost.id != post.id)
        ).scalar()
        if same_title:
            flash("There's already a post with that title. Please choose a different one.")
            return render_template("make-post.html", form=edit_form, is_edit=True, current_img=post.img_url)

        post.title = title
        post.subtitle = edit_form.subtitle.data
        # OLD: replace the link with whatever was typed
        # post.img_url = edit_form.img_url.data
        # NEW: only change the picture if a new one was chosen; otherwise keep the current one
        if edit_form.image.data:
            new_url = save_uploaded_image(edit_form.image.data)
            delete_uploaded_image(post.img_url)    # remove the old file (only if it was an upload)
            post.img_url = new_url
        # author stays the same: editing a post doesn't change who wrote it
        post.body = nh3.clean(edit_form.body.data)
        db.session.commit()
        return redirect(url_for("show_post", post_id=post.id))
    # current_img lets the page show the picture the post has right now
    return render_template("make-post.html", form=edit_form, is_edit=True, current_img=post.img_url)


# Authors can delete their own posts (the admin can delete any post)
# POST only, with a csrf token, same as deleting comments
@app.route("/delete/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
    post_to_delete = db.get_or_404(BlogPost, post_id)
    if not post_to_delete.can_be_managed_by(current_user):
        abort(403)
    delete_uploaded_image(post_to_delete.img_url)   # remove its uploaded picture file too
    db.session.delete(post_to_delete)
    db.session.commit()
    return redirect(url_for('get_all_posts'))


def save_uploaded_image(file):
    """Saves an uploaded picture in static/uploads and returns the URL to show it."""
    # secure_filename cleans it, and we only keep the extension (.jpg, .png ...)
    extension = os.path.splitext(secure_filename(file.filename))[1].lower()
    # A random name, so two uploads called photo.jpg never overwrite each other
    filename = f"{uuid.uuid4().hex}{extension}"
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    return url_for('static', filename=f'uploads/{filename}')


def delete_uploaded_image(img_url):
    uploads_prefix = url_for('static', filename='uploads/')
    if img_url and img_url.startswith(uploads_prefix):
        path = os.path.join(app.config['UPLOAD_FOLDER'], os.path.basename(img_url))
        if os.path.exists(path):
            os.remove(path)


# A request bigger than MAX_CONTENT_LENGTH makes Flask raise a 413 error
@app.errorhandler(413)
def file_too_large(error):
    #This shows a friendly message instead
    flash("That picture is too big. Please choose one under 5 MB.")
    return redirect(request.url)


@app.route("/about")
def about():
    return render_template("about.html")






def send_contact_email(name, email, phone, message):
    if not MY_EMAIL or not MY_EMAIL_APP_PASSWORD:
        print("Email isn't set up: MY_EMAIL / MY_EMAIL_APP_PASSWORD are missing.")
        return False

    msg = EmailMessage()
    msg["Subject"] = f"New message from {name} (Kwaku's Blog)"
    msg["From"] = MY_EMAIL
    msg["To"] = MY_EMAIL            # sending the message to my email
    msg["Reply-To"] = email         # so pressing Reply in Gmail answers the visitor
    msg.set_content(f"Name: {name}\nEmail: {email}\nPhone: {phone}\n\nMessage:\n{message}")

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as connection:
            connection.starttls()   # encrypt the connection before logging in
            connection.login(MY_EMAIL, MY_EMAIL_APP_PASSWORD)
            connection.send_message(msg)
        return True
    except (smtplib.SMTPException, OSError) as error:
        print("Couldn't send the contact email:", error)
        return False


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        # request.form holds what was typed, keyed by each input's name="..." in contact.html.
        # .strip() removes spaces; .replace() removes line breaks, which aren't allowed in email headers.
        name = request.form.get("name", "").strip().replace("\n", " ").replace("\r", " ")
        email = request.form.get("email", "").strip().replace("\n", "").replace("\r", "")
        phone = request.form.get("phone", "").strip()
        message = request.form.get("message", "").strip()

        if not name or not email or not message:
            flash("Please fill in your name, email and message.")
            # send back what they typed so they don't lose it
            return render_template("contact.html", form_data=request.form)

        if send_contact_email(name, email, phone, message):
            flash("Thanks! Your message was sent. I'll get back to you soon.")
        else:
            flash("Sorry, your message couldn't be sent right now. Please try again later.")
            return render_template("contact.html", form_data=request.form)
        # redirect after a successful POST, so refreshing the page doesn't send it twice
        return redirect(url_for("contact"))

    return render_template("contact.html", form_data={})

if __name__ == "__main__":
    app.run(debug=False, port=5002)
