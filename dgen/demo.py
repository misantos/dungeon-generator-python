# demo.py
from dgen import GetExampleInput, Output, Generate
import dgen_implc  # IMPORTANTE: garante que as implementações de dgen_impl estão anexadas

def smoke_run(seed=0, w=80, h=50):
    inp = GetExampleInput()
    # Ajuste para um mapa menor (mais legível no terminal) e seed controlada
    inp.m_seed = seed
    inp.m_width = w
    inp.m_height = h

    out = Output()
    Generate(inp, out)
    return inp, out

def print_summary(out):
    print(f"Salas:      {len(out.m_rooms)}")
    print(f"Entradas:   {len(out.m_entrances)}")
    print(f"Caminhos:   {len(out.m_paths)}")
    if out.m_rooms:
        print("Primeira sala:", out.m_rooms[0])
    if out.m_paths:
        s, v = out.m_paths[0]
        print("Primeiro path: start=", s, " vec=", v)

def raster_ascii(out, pad=1):
    # Converte Rooms (Rects) e Paths (start+vec) em um grid ASCII (# parede, . chão)
    W = max((r.x + r.w for r in out.m_rooms), default=0) + pad
    H = max((r.y + r.h for r in out.m_rooms), default=0) + pad
    for (p, v) in out.m_paths:
        W = max(W, p.x + abs(v.x) + pad)
        H = max(H, p.y + abs(v.y) + pad)

    grid = [["#" for _ in range(W)] for _ in range(H)]

    # salas
    for r in out.m_rooms:
        for y in range(r.y, r.y + r.h):
            if 0 <= y < H:
                for x in range(r.x, r.x + r.w):
                    if 0 <= x < W:
                        grid[y][x] = "."

    # caminhos (linhas retas em x ou y)
    for (p, v) in out.m_paths:
        x, y = p.x, p.y
        dx = 0 if v.x == 0 else (1 if v.x > 0 else -1)
        dy = 0 if v.y == 0 else (1 if v.y > 0 else -1)
        steps = abs(v.x) + abs(v.y)
        for _ in range(steps + 1):
            if 0 <= y < H and 0 <= x < W:
                grid[y][x] = "."
            x += dx
            y += dy

    print("\n".join("".join(row) for row in grid))

if __name__ == "__main__":
    inp, out = smoke_run(seed=123, w=80, h=48)
    print_summary(out)

    # opcional: ver mapa ASCII (comente se ficar muito grande)
    raster_ascii(out)
