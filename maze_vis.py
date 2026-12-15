'''Visualization of maze path finding (tkinter).

Command line usage:
    python maze_vis.py dfs_simple 3
    python maze_vis.py bfs_simple 2 --run --delay 100

Or from code:
    m = Maze(MAZE3)
    vis = MazeVisualizer(m)
    vis.finish(m.find_dfs_simple(vis))

Controls: space = run/pause, → = single step,
+/- = faster/slower, Esc or closing the window = quit.
'''

import argparse
import collections
import tkinter as tk

from tut9 import Maze, Tile, MAZE1, MAZE2, MAZE3


class VisualizationClosed(Exception):
    '''The window was closed in the middle of the search.'''


class MazeVisualizer:
    COLORS = {
        'wall':    '#2b2d42',
        'floor':   '#f4f1ea',
        'grid':    '#e2ddd0',
        'start':   '#cdebd6',
        'goal':    '#f7c9c9',
        'visited': '#ffe49a',
        'waiting': '#3a7bd5',  # paths in the queue/stack
        'current': '#e4572e',  # path currently being explored
        'found':   '#2a9d5c',  # the path that was found
        'text':    '#2b2d42',
    }

    def __init__(self, maze, title='Maze', cell=40, delay=300, paused=True):
        self.maze = maze
        self.cell = cell
        self.delay = delay      # delay between steps in ms
        self.paused = paused
        self.closed = False
        self.finished = False
        self.steps = 0
        self.visited = None
        self._after = None
        self._info = ''

        self.root = tk.Tk()
        self.root.title(title)
        self.root.resizable(False, False)
        rows = len(maze.tiles)
        cols = max(len(row) for row in maze.tiles)
        self.canvas = tk.Canvas(self.root, width=cols * cell, height=rows * cell,
                                bg=self.COLORS['floor'], highlightthickness=0)
        self.canvas.pack()
        self._make_legend()
        self.status = tk.Label(self.root, anchor='w', justify='left', padx=6,
                               wraplength=cols * cell - 12)
        self.status.pack(fill='x')
        tk.Label(self.root, anchor='w', padx=6, fg='#666',
                 text='space: run/pause   →: step   +/−: speed   Esc: quit'
                 ).pack(fill='x')

        # wait_variable() waits until someone writes to the variable
        self._go = tk.BooleanVar(value=False)
        self.root.bind('<space>', lambda e: self._toggle())
        self.root.bind('<Right>', lambda e: self._single_step())
        for key in ('<plus>', '<KP_Add>', '<equal>', '<Up>'):
            self.root.bind(key, lambda e: self._speed(0.5))
        for key in ('<minus>', '<KP_Subtract>', '<Down>'):
            self.root.bind(key, lambda e: self._speed(2))
        self.root.bind('<Escape>', lambda e: self._close())
        self.root.protocol('WM_DELETE_WINDOW', self._close)

        self._draw_maze()
        self._set_status('Ready. Space = run, → = single step.')
        self.root.update()

    # ----- Interface for the find_* methods -----

    def step(self, container, current, visited=None):
        '''Call in every iteration of the search.

        container ... queue/stack of waiting paths (without the current one)
        current   ... path currently being explored
        visited   ... set of visited tiles (optional)
        '''
        self.steps += 1
        self.visited = visited
        self._draw_state(container, current, visited)

        info = f'step {self.steps}   waiting paths: {len(container)}\n' \
               f'current path length: {len(current) - 1}' + self._repeat_note(current)
        if visited is not None:
            info += f'   visited: {len(visited)}'
        self._set_status(info)
        self._wait()

    def finish(self, path):
        '''Shows the result and keeps the window open until the user closes it.'''
        self.finished = True
        self._cancel()
        self.canvas.delete('dyn')
        if self.visited is not None:
            self._draw_visited(self.visited)
        if path is None:
            self._set_status(f'No path exists (after {self.steps} steps).')
        else:
            self._draw_path(path, self.COLORS['found'], self.cell // 4)
            self._draw_repeats(path, self.COLORS['found'])
            self._set_status(f'Path found after {self.steps} steps, '
                             f'length {len(path) - 1}{self._repeat_note(path)}.')
        self.canvas.tag_raise('label')
        self.root.mainloop()

    # ----- Drawing -----

    def _center(self, pos):
        return (pos.x + 0.5) * self.cell, (pos.y + 0.5) * self.cell

    def _rect(self, x, y, inset=0):
        c = self.cell
        return x * c + inset, y * c + inset, (x + 1) * c - inset, (y + 1) * c - inset

    def _circle(self, pos, r, **kw):
        x, y = self._center(pos)
        return self.canvas.create_oval(x - r, y - r, x + r, y + r, tags='dyn', **kw)

    def _draw_maze(self):
        col = self.COLORS
        for y, row in enumerate(self.maze.tiles):
            for x, t in enumerate(row):
                if t == Tile.WALL:
                    self.canvas.create_rectangle(*self._rect(x, y), fill=col['wall'],
                                                 outline=col['wall'])
                else:
                    self.canvas.create_rectangle(*self._rect(x, y), fill=col['floor'],
                                                 outline=col['grid'])
        for pos, letter, color in ((self.maze.start, 'S', col['start']),
                                   (self.maze.goal, 'G', col['goal'])):
            self.canvas.create_rectangle(*self._rect(pos.x, pos.y), fill=color,
                                         outline=col['grid'])
            self.canvas.create_text(*self._center(pos), text=letter, tags='label',
                                    fill=col['text'],
                                    font=('Helvetica', self.cell // 2, 'bold'))

    def _draw_visited(self, visited):
        for p in visited:
            if p != self.maze.start and p != self.maze.goal:
                self.canvas.create_rectangle(*self._rect(p.x, p.y, 1), tags='dyn',
                                             fill=self.COLORS['visited'], width=0)

    def _draw_path(self, path, color, width):
        if len(path) > 1:
            pts = [coord for p in path for coord in self._center(p)]
            self.canvas.create_line(*pts, fill=color, width=width, tags='dyn',
                                    capstyle='round', joinstyle='round')

    def _draw_repeats(self, path, color):
        '''Marks tiles that the path passes through more than once (a loop).'''
        for p, k in collections.Counter(path).items():
            if k > 1:
                x0, y0, _, _ = self._rect(p.x, p.y)
                self.canvas.create_text(x0 + 3, y0 + 1, text=f'{k}×', anchor='nw',
                                        tags='dyn', fill=color,
                                        font=('Helvetica', self.cell // 4, 'bold'))

    @staticmethod
    def _repeat_note(path):
        distinct = len(set(path))
        if distinct == len(path):
            return ''
        return f' (repeats tiles, only {distinct} distinct)'

    def _draw_state(self, container, current, visited):
        c, col = self.cell, self.COLORS
        self.canvas.delete('dyn')
        if visited is not None:
            self._draw_visited(visited)

        # Waiting paths share prefixes (together they form a tree),
        # so we draw each edge only once.
        edges = set()
        ends = collections.Counter()
        for path in container:
            for a, b in zip(path, path[1:]):
                edges.add(frozenset((a, b)))
            ends[path[-1]] += 1
        for e in edges:
            a, b = tuple(e)
            self.canvas.create_line(*self._center(a), *self._center(b), tags='dyn',
                                    fill=col['waiting'], width=max(2, c // 10),
                                    capstyle='round')

        # Current path
        self._draw_path(current, col['current'], max(3, c // 5))
        self._draw_repeats(current, col['current'])

        # Ends of waiting paths; number = how many paths end on this tile
        for p, k in ends.items():
            self._circle(p, c * 0.22, fill=col['waiting'], outline='white')
            if k > 1:
                self.canvas.create_text(*self._center(p), text=str(k), tags='dyn',
                                        fill='white', font=('Helvetica', c // 4, 'bold'))

        # Head of the current path
        self._circle(current[-1], c * 0.3, fill=col['current'], outline=col['text'],
                     width=2)
        self.canvas.tag_raise('label')

    def _make_legend(self):
        frame = tk.Frame(self.root)
        frame.pack(fill='x', padx=6, pady=(4, 0))
        for color, text in ((self.COLORS['current'], 'current path'),
                            (self.COLORS['waiting'], 'in queue/stack'),
                            (self.COLORS['visited'], 'visited')):
            sw = tk.Canvas(frame, width=14, height=14, highlightthickness=0)
            sw.create_rectangle(1, 1, 13, 13, fill=color, outline='')
            sw.pack(side='left')
            tk.Label(frame, text=text).pack(side='left', padx=(2, 12))

    def _set_status(self, text=None):
        '''Sets the status line text (None = only redraw the mode).'''
        if text is not None:
            self._info = text
        mode = 'paused' if self.paused else f'running ({self.delay} ms/step)'
        if self.finished:
            mode = 'done'
        self.status.config(text=f'[{mode}]  {self._info}')

    # ----- Run control -----

    def _wait(self):
        '''Blocks the search until it should continue (timer or key press).

        Meanwhile, wait_variable() handles window events, so the GUI stays responsive.
        '''
        if not self.paused:
            self._after = self.root.after(self.delay, self._advance)
        self.root.wait_variable(self._go)
        self._cancel()
        if self.closed:
            self.root.destroy()
            raise VisualizationClosed

    def _advance(self):
        self._after = None
        self._go.set(True)

    def _cancel(self):
        if self._after is not None:
            self.root.after_cancel(self._after)
            self._after = None

    def _toggle(self):
        if self.finished:
            return
        self.paused = not self.paused
        if self.paused:
            self._cancel()
            self._set_status()
        else:
            self._advance()

    def _single_step(self):
        if self.finished:
            return
        self.paused = True
        self._advance()

    def _speed(self, factor):
        self.delay = min(5000, max(5, int(self.delay * factor)))
        if not self.finished:
            self._set_status()

    def _close(self):
        if self.finished:
            self.root.destroy()
        else:
            # The window is destroyed in _wait(), which then raises an exception
            self.closed = True
            self._advance()


ALGORITHMS = {
    'dfs_simple': Maze.find_dfs_simple,
    'bfs_simple': Maze.find_bfs_simple,
    'path': Maze.find_path,
}
MAZES = {'1': MAZE1, '2': MAZE2, '3': MAZE3}


def main():
    ap = argparse.ArgumentParser(description='Visualization of maze path finding')
    ap.add_argument('algorithm', nargs='?', default='path', choices=ALGORITHMS)
    ap.add_argument('maze', nargs='?', default='1', choices=MAZES)
    ap.add_argument('--delay', type=int, default=300, help='ms per step (default 300)')
    ap.add_argument('--cell', type=int, default=40, help='tile size in px')
    ap.add_argument('--run', action='store_true', help='start running instead of paused')
    args = ap.parse_args()

    maze = Maze(MAZES[args.maze])
    vis = MazeVisualizer(maze, title=f'{args.algorithm} – MAZE{args.maze}',
                         cell=args.cell, delay=args.delay, paused=not args.run)
    try:
        path = ALGORITHMS[args.algorithm](maze, vis)
    except VisualizationClosed:
        return
    vis.finish(path)


if __name__ == '__main__':
    main()
