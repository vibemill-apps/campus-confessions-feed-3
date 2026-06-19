import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime
import re

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-prod')

# ---------------------------------------------------------------------------
# In-memory data store (SLOP TIER) – refresh resets feed
# ---------------------------------------------------------------------------
posts = []
comments = {}
reactions = {}
next_post_id = 1
next_comment_id = 1

# simple word blocklist (banger-ish but works here)
BLOCKED_WORDS = ['badword1', 'badword2', 'slur']

def moderate_text(text):
    for word in BLOCKED_WORDS:
        if word.lower() in text.lower():
            return False
    return True

@app.route('/')
def feed():
    # sort by newest first (or chronological? we'll do newest first)
    sorted_posts = sorted(posts, key=lambda p: p['created_at'], reverse=True)
    return render_template('feed.html', posts=sorted_posts, comments=comments, reactions=reactions)

@app.route('/post/new', methods=['GET', 'POST'])
def new_post():
    if request.method == 'POST':
        topic = request.form.get('topic', 'General').strip()
        content = request.form.get('content', '').strip()
        if not content:
            flash('Content required')
            return redirect(url_for('new_post'))
        if not moderate_text(content):
            flash('Post contains inappropriate content')
            return redirect(url_for('new_post'))
        global next_post_id
        post = {
            'id': next_post_id,
            'author': 'Anonymous',
            'content': content,
            'topic': topic,
            'created_at': datetime.utcnow(),
        }
        posts.append(post)
        reactions[post['id']] = {'likes': 0, 'hearts': 0}
        comments[post['id']] = []
        next_post_id += 1
        flash('Post added')
        return redirect(url_for('feed'))
    topics = ['General', 'Exams', 'Relationships', 'Identity', 'Sleep', 'Anxiety', 'Burnout']
    return render_template('new_post.html', topics=topics)

@app.route('/posts/<int:post_id>')
def post_detail(post_id):
    post = next((p for p in posts if p['id'] == post_id), None)
    if not post:
        flash('Post not found')
        return redirect(url_for('feed'))
    post_comments = comments.get(post_id, [])
    post_reactions = reactions.get(post_id, {'likes': 0, 'hearts': 0})
    return render_template('post_detail.html', post=post, comments=post_comments, reactions=post_reactions)

@app.route('/posts/<int:post_id>/comment', methods=['POST'])
def add_comment(post_id):
    if post_id not in comments:
        flash('Post not found')
        return redirect(url_for('feed'))
    content = request.form.get('content', '').strip()
    if not content:
        flash('Comment cannot be empty')
        return redirect(url_for('post_detail', post_id=post_id))
    if not moderate_text(content):
        flash('Comment contains inappropriate content')
        return redirect(url_for('post_detail', post_id=post_id))
    global next_comment_id
    comment = {
        'id': next_comment_id,
        'author': 'Anonymous',
        'content': content,
        'created_at': datetime.utcnow(),
        'parent_id': None
    }
    comments[post_id].append(comment)
    next_comment_id += 1
    flash('Comment added')
    return redirect(url_for('post_detail', post_id=post_id))

@app.route('/posts/<int:post_id>/react/<reaction_type>', methods=['POST'])
def react(post_id, reaction_type):
    if reaction_type not in ('like', 'heart'):
        return jsonify({'error': 'Invalid reaction'}), 400
    if post_id not in reactions:
        return jsonify({'error': 'Post not found'}), 404
    if reaction_type == 'like':
        reactions[post_id]['likes'] += 1
    elif reaction_type == 'heart':
        reactions[post_id]['hearts'] += 1
    return redirect(request.referrer or url_for('feed'))

# seed posts (generic usernames as per named-attribution)
SEED_POSTS = [
    {'topic': 'Exams', 'content': 'Feeling super anxious about finals. Can’t sleep, can’t focus. Anyone else?'},
    {'topic': 'Relationships', 'content': 'My partner doesn’t understand my depression. They say I’m just lazy.'},
    {'topic': 'Identity', 'content': 'Imposter syndrome is killing me. I feel like I don’t belong here.'},
    {'topic': 'Sleep', 'content': 'Insomnia since midterms. I’m running on fumes and coffee.'},
    {'topic': 'General', 'content': 'Just wanted to say: it’s okay to not be okay. You’re not alone.'},
]
for i, s in enumerate(SEED_POSTS):
    post = {
        'id': next_post_id,
        'author': 'user42',
        'content': s['content'],
        'topic': s['topic'],
        'created_at': datetime.utcnow(),
    }
    posts.append(post)
    reactions[post['id']] = {'likes': 0, 'hearts': 0}
    comments[post['id']] = []
    next_post_id += 1

if __name__ == '__main__':
    app.run(debug=True)
