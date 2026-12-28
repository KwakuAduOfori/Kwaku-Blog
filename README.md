# The Blog Haven

A blog where anyone can make an account, share their thoughts and comment on other people's posts. I built it with Flask during Angela Yu's 100 Days of Code. It had me really stressed, but I pulled through.

## Features

- Register, log in and log out
- Any logged-in user can write a post, with a text editor and a cover picture from their device
- Authors can edit and delete their own posts, and the admin can manage every post
- Comments that you can edit or delete, but only your own
- Profile pictures from Gravatar
- A contact form that sends the message straight to my email

## Built with

- Python
- Flask (Flask-Login, Flask-WTF, Flask-CKEditor, Bootstrap-Flask)
- SQLAlchemy and SQLite
- HTML, CSS, Bootstrap and a little JavaScript

## Running on bash

I run it on Python 3.13.

```bash
pip install -r requirements.txt
python main.py
```

Before you run it, make a `.env` file next to `main.py`:

```
SECRET_KEY=any-long-random-text
MY_EMAIL=
MY_EMAIL_APP_PASSWORD=
```

The two email lines are only for the contact form. If it's Gmail, use an app password, not your normal one.

Then open http://localhost:5002. The database makes itself the first time you run it, and the first person to register becomes the admin.

## My learning experience

- **Relationships:** I didn't need an `author` column in the posts table, because the author is just a user in the users table. I used a relationship to get that info instead, and it fills in the `author_id` for me.
- **Passwords:** it isn't good practice to store them as plain text, so they get hashed immediately. Salting also means two people with the same password don't end up with the same hash.
- **`@wraps`:** without it, every route using my `admin_only` decorator would be called "decorator", and Flask throws an error because the names clash.

## Further Plans

- Put it online
- Move from SQLite to PostgreSQL

## Credits

This started as the blog project from [100 Days of Code](https://www.udemy.com/course/100-days-of-code/) by Angela Yu, using the [Clean Blog](https://github.com/StartBootstrap/startbootstrap-clean-blog) template. I had help from Claude with the design and some of the newer features, like the picture uploads instead of pasting an IMG url.
