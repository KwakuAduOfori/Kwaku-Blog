from flask_login import current_user
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileSize
from wtforms import StringField, SubmitField, PasswordField, EmailField, PasswordField, TextAreaField
from wtforms.validators import DataRequired, URL, Email
from flask_ckeditor import CKEditorField




# WTForm for creating a blog post
class CreatePostForm(FlaskForm):
    title = StringField("Blog Post Title", validators=[DataRequired()])
    subtitle = StringField("Subtitle", validators=[DataRequired()])
    # OLD: paste an image link instead of uploading a picture
    # img_url = StringField("Blog Image URL", validators=[DataRequired(), URL()])

    # NEW: pick a picture from your device.
    # FileAllowed only accepts image file types, FileSize caps it at 5 MB.
    # It isn't required here, because when EDITING you can keep the current picture.
    # The add_new_post route checks that a NEW post has one.
    image = FileField("Cover Image", validators=[
        FileAllowed(["jpg", "jpeg", "png", "gif", "webp"], "Images only: jpg, png, gif or webp."),
        FileSize(max_size=5 * 1024 * 1024, message="The image must be 5 MB or smaller."),
    ])
    body = CKEditorField("Blog Content", validators=[DataRequired()])
    submit = SubmitField("Submit Post")


# TODO: Create a RegisterForm to register new users
class RegisterForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired()])
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Submit")



# TODO: Create a LoginForm to login existing users
class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Submit")


# TODO: Create a CommentForm so users can leave comments below posts
class CommentForm(FlaskForm):
    # A plain text box (no CKEditor toolbar). render_kw adds HTML attributes to the box:
    # a placeholder, and rows=1 so it starts as a single line.
    comment = TextAreaField("Comment", validators=[DataRequired()],
                            render_kw={"placeholder": "Add a comment…", "rows": 1})
    submit = SubmitField("Comment")




