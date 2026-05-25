/**
 * MSW Request Handlers
 * Mock API responses for testing
 */

import { rest } from 'msw';
import { posts, users, comments } from './data';

export const handlers = [
  // Auth endpoints
  rest.post('/api/auth/login', (req, res, ctx) => {
    const { email, password } = req.body;
    const user = users.find((u) => u.email === email);

    if (!user || password !== 'password123') {
      return res(
        ctx.status(401),
        ctx.json({ error: 'Invalid credentials' })
      );
    }

    return res(
      ctx.status(200),
      ctx.json({
        user,
        access_token: 'mock-token',
        csrf_token: 'mock-csrf',
      })
    );
  }),

  rest.post('/api/auth/register', (req, res, ctx) => {
    const { email, name } = req.body;
    const newUser = {
      id: String(users.length + 1),
      email,
      name,
      avatar: null,
      headline: '',
      bio: '',
      sector: '',
      trustScore: 0,
    };
    users.push(newUser);

    return res(
      ctx.status(201),
      ctx.json({
        user: newUser,
        access_token: 'mock-token',
        csrf_token: 'mock-csrf',
      })
    );
  }),

  rest.get('/api/auth/me', (req, res, ctx) => {
    const user = users[0];
    return res(ctx.status(200), ctx.json(user));
  }),

  // Posts endpoints
  rest.get('/api/posts', (req, res, ctx) => {
    return res(ctx.status(200), ctx.json(posts));
  }),

  rest.post('/api/posts', (req, res, ctx) => {
    const { content, visibility, images } = req.body;
    const newPost = {
      id: String(posts.length + 1),
      content,
      visibility,
      images: images || [],
      author: users[0],
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      likes: [],
      comments: [],
      shares: 0,
      isLiked: false,
      isBookmarked: false,
    };
    posts.unshift(newPost);

    return res(ctx.status(201), ctx.json(newPost));
  }),

  rest.post('/api/posts/:id/like', (req, res, ctx) => {
    const { id } = req.params;
    const post = posts.find((p) => p.id === id);

    if (!post) {
      return res(ctx.status(404), ctx.json({ error: 'Post not found' }));
    }

    post.isLiked = true;
    post.likes.push({
      id: String(post.likes.length + 1),
      userId: users[0].id,
      type: 'post',
      targetId: id,
    });

    return res(ctx.status(200), ctx.json(post));
  }),

  rest.delete('/api/posts/:id/like', (req, res, ctx) => {
    const { id } = req.params;
    const post = posts.find((p) => p.id === id);

    if (!post) {
      return res(ctx.status(404), ctx.json({ error: 'Post not found' }));
    }

    post.isLiked = false;
    post.likes = post.likes.filter((l) => l.userId !== users[0].id);

    return res(ctx.status(200), ctx.json(post));
  }),

  // Comments endpoints
  rest.post('/api/posts/:id/comments', (req, res, ctx) => {
    const { id } = req.params;
    const { content, parentId } = req.body;
    const post = posts.find((p) => p.id === id);

    if (!post) {
      return res(ctx.status(404), ctx.json({ error: 'Post not found' }));
    }

    const newComment = {
      id: String(comments.length + 1),
      content,
      author: users[0],
      postId: id,
      parentId: parentId || null,
      isReply: !!parentId,
      createdAt: new Date().toISOString(),
      likes: [],
      replies: [],
    };

    comments.push(newComment);
    post.comments.push(newComment);

    return res(ctx.status(201), ctx.json(newComment));
  }),

  // Network endpoints
  rest.get('/api/connections', (req, res, ctx) => {
    return res(ctx.status(200), ctx.json(users.slice(1, 5)));
  }),

  rest.post('/api/connections/:id/request', (req, res, ctx) => {
    const { id } = req.params;
    return res(ctx.status(200), ctx.json({ message: 'Connection request sent' }));
  }),

  // Offline queue status
  rest.get('/api/offline/status', (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        pending: 0,
        processing: 0,
        completed: 0,
        failed: 0,
      })
    );
  }),

  // Performance metrics
  rest.post('/api/performance', (req, res, ctx) => {
    return res(ctx.status(200), ctx.json({ received: true }));
  }),

  // Analytics
  rest.post('/api/analytics/track', (req, res, ctx) => {
    return res(ctx.status(200), ctx.json({ received: true }));
  }),

  // Error reporting
  rest.post('/api/errors/report', (req, res, ctx) => {
    return res(ctx.status(200), ctx.json({ received: true }));
  }),
];
