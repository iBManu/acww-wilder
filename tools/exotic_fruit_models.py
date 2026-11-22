"""Build the low-poly Nintendo DS display lists for the six exotic fruits."""
from math import cos, sin, tau
from pathlib import Path
from struct import pack


def ellipsoid(mesh, rings, color, sides=6, angle=0):
    """rings: (y, x centre, z centre, x radius, z radius)."""
    loops = [[(round(x + rx*cos(i*tau/sides+angle)), y,
               round(z + rz*sin(i*tau/sides+angle))) for i in range(sides)]
             for y, x, z, rx, rz in rings]
    for lo, hi in zip(loops, loops[1:]):
        for i in range(sides):
            j = (i+1) % sides
            face = lo[i], lo[j], hi[j], hi[i]
            if lo[i] == lo[j]:
                face = face[1:]
            elif hi[i] == hi[j]:
                face = face[:3]
            mesh.append((color, face))


def leaf(mesh, x, y, z, dx=800, dz=550):
    mesh.append(((12, 21, 4), ((x, y, z), (x+dx//3, y+170, z+dz),
                               (x+dx, y+300, z+dz//2), (x+dx//2, y+100, z-190))))


def fruit(species):
    mesh = []
    if species == 0:
        ellipsoid(mesh, [(70, -250, 0, 0, 0), (330, -450, 0, 950, 620),
                         (790, 0, 0, 1380, 720), (1250, 390, 0, 680, 590),
                         (1480, 950, 0, 0, 0)], (31, 26, 3))
        leaf(mesh, 430, 1310, 0)
    elif species == 1:
        ellipsoid(mesh, [(70,0,0,0,0),(340,0,0,720,710),(1020,0,0,915,820),
                         (1590,0,0,580,515),(1810,0,0,0,0)], (29, 7, 11), angle=.2)
        leaf(mesh, 0, 1660, 0)
    elif species == 2:
        ellipsoid(mesh, [(75, 440, 0, 0, 0), (380, 370, 0, 930, 670),
                         (930, 10, 0, 1290, 790), (1620,-430,0,850,650),
                         (2030,-640,0,0,0)], (31, 18, 3))
        leaf(mesh, -740, 1800, 0, -850)
    elif species == 3:
        ellipsoid(mesh, [(60,0,0,0,0),(520,0,0,1100,850),(1250,0,0,1230,1040),
                         (1870,0,0,710,600),(2080,0,0,0,0)], (17, 21, 5))
        for i in range(6):
            angle=i*tau/6
            p = round(1050*cos(angle)), round(920*sin(angle))
            tip = round(1680*cos(angle)), 1200, round(1390*sin(angle))
            mesh.append(((20, 24, 6), ((p[0]-180, 850, p[1]-180),
                                      (p[0]+180, 880, p[1]+180), tip)))
        leaf(mesh, 0, 2020, 0, 570)
    elif species == 4:
        ellipsoid(mesh, [(60,0,0,0,0),(320,0,0,850,760),(800,0,0,1190,1020),
                         (1330,0,0,1040,870),(1600,0,0,0,0)], (31, 13, 2))
        for d in (-1,1):
            leaf(mesh, 0, 1500, -100, d*810, -470)
            leaf(mesh, 0, 1500, 45, d*650, 660)
    else:
        for u, z in ((-180,-410),(20,220),(260,660)):
            ellipsoid(mesh, [(80, u-300,z,0,0),(280,u-240,z,920,250),
                             (740,u+220,z,890,215),
                             (1510,u+970,z,0,0)], (31, 27, 4), 4)
        leaf(mesh, 1000, 1310, 0, 500)
    return mesh


def draw_list(mesh, species):
    commands = [(0x2A, (0,)), (0x29, (0x001F00C0,))]
    for sides in (3,4):
        commands.append((0x40, (sides-3,)))
        for idx, (color, face) in enumerate(mesh):
            if len(face) != sides:
                continue
            if species == 1 and idx % 3 == 0 and sides == 4:
                color = (31, 12, 16)
            a, b, c = face[:3]
            # Fixed lighting baked into each face.
            u = tuple(b[i]-a[i] for i in range(3))
            v = tuple(c[i]-a[i] for i in range(3))
            nx, ny, nz = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2],
                          u[0]*v[1]-u[1]*v[0])
            fr = (nx*2 - ny*3 - nz*4) / max(1, abs(nx)+abs(ny)+abs(nz))
            lum = .83 + fr*.047
            rgb = sum(max(0, min(31, round(col*lum))) << 5*i for i,col in enumerate(color))
            commands.append((0x20, (rgb,)))
            for x,y,z in face:
                x, y, z = x*5//4, y*3//2, z*5//4
                commands.append((0x23, ((x & 65535) | ((y & 65535)<<16), z & 65535)))
        commands.append((0x41, ()))
    result = bytearray()
    for off in range(0, len(commands), 4):
        batch = commands[off:off+4]
        result.extend(bytes(cmd for cmd,_ in batch).ljust(4,b'\0'))
        for _, values in batch:
            result.extend(pack('<'+'I'*len(values), *values))
    return result


def sprite_list(filename):
    """Use the supplied artwork for the world shape, not a substitute fruit."""
    from PIL import Image
    image=Image.open(Path(__file__).resolve().parent/'ui_sprites'/filename).convert('RGBA')
    commands=[(0x2A,(0,)),(0x29,(0x001F00C0,)),(0x40,(1,))]
    for y in range(image.height):
        x=0
        while x<image.width:
            color=image.getpixel((x,y));end=x+1
            while end<image.width and image.getpixel((end,y))==color:end+=1
            if color[3]>=128:
                rgb=sum((color[k]>>3)<<(k*5) for k in range(3))
                commands.append((0x20,(rgb,)))
                for vertex,(px,py) in enumerate([(x,y),(end,y),(end,y+1),(x,y+1)]):
                    vx=(px-image.width//2)*180;vy=(image.height-py)*180
                    xy=(vx&65535)|((vy&65535)<<16)
                    # First vertex establishes Z=0; the remaining XY commands
                    # preserve it and reduce the resident display-list size.
                    commands.append((0x23,(xy,0)) if vertex==0 else (0x25,(xy,)))
            x=end
    commands.append((0x41,()))
    out=bytearray()
    for off in range(0,len(commands),4):
        batch=commands[off:off+4];out.extend(bytes(c for c,_ in batch).ljust(4,b'\0'))
        for _,values in batch:out.extend(pack('<'+'I'*len(values),*values))
    return out


def exotic_fruit_models(src: Path, dst: Path):
    models=[sprite_list('lemon2-small.png')]+[draw_list(fruit(i),i) for i in range(1,6)]+[sprite_list('fig-small.png')]
    header,data=bytearray(),bytearray()
    for model in models:
        header.extend(pack('<II',8*len(models)+len(data),len(model)));data.extend(model)
    path=Path('fg/icon/xfruit.bin');(dst/path).write_bytes(header+data)
    paths=[path]
    for i,model in enumerate(models):
        path=Path(f'fg/icon/xfruit{i}.bin');(dst/path).write_bytes(model);paths.append(path)
    return paths
