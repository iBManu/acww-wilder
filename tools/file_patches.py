"""
NitroFS file edits for AC:WW+ (applied by tools/build_rom.py on fresh vanilla copies).

New text is English in every language (owner decision 2026-10-19: English first, other languages fall back
to the English text until translated).
"""
from pathlib import Path
import struct

from toolwheel_files import toolwheel_files
import bmg_tool
from region_resources import languages, table_path, item_name_offset
from exotic_fruit_models import exotic_fruit_models
from design_use_files import design_use_files
from calendar_files import calendar_files
from storage_files import storage_files
from ambassador_files import ambassador_files
from analysis.nitro_tex import dict_names, find_tex0, lz10

LANGS = ["ENG", "FRN", "GER", "ITA", "SPN"]


def look_menu_text(src: Path, dst: Path):
    """Features 3 + 4: 'Change my look.' in the upstairs phone's Service Center (src/skin_tone.c)."""
    out = []
    for lang in LANGS:
        rel = Path("script") / lang / "select" / "select2.bmg"
        b = bmg_tool.Bmg(src / rel)
        assert b.msgs[22][0] == b"", f"{rel}: select2 #22 is not empty"
        b.msgs[22][0] = bmg_tool.encode("Change my look.")
        b.save(dst / rel)
        out.append(rel)

        rel = Path("script") / lang / "message" / "sp" / "etc" / "sequence1_.bmg"
        b = bmg_tool.Bmg(src / rel)
        assert len(b.msgs) == 0x43, f"{rel}: expected 0x43 messages, found {len(b.msgs)}"
        ask_attr = b.msgs[17][1]                      # a question with inline choices ("how should they talk")

        def reply_to(nxt):                            # a reply that continues to message nxt
            a = bytearray(b.msgs[16][1])
            a[4] = nxt
            return bytes(a)

        new = [
            # 0x43 look menu: 4 choices -> skin question, shoes, socks, "anything else?"
            ("What would you like to\nchange?{2:2:4447481f}\nSkin tone.\nShoes.\nSocks.\nThat's all.", ask_attr),
            # 0x44 skin question: Lighter / Darker -> 0x45 / 0x46, This is fine -> look menu
            ("What kind of skin tone\nwould you like?{2:1:454643}\nLighter.\nDarker.\nThis is fine.", ask_attr),
            # 0x45 / 0x46 skin replies -> back to the skin question
            ("There we go!{1:0:0500}\nHow does that look?", reply_to(0x44)),
            ("There we go!{1:0:0500}\nHow does that look?", reply_to(0x44)),
            # 0x47 / 0x48 shoe / sock replies -> back to the look menu
            ("How about these shoes?", reply_to(0x43)),
            ("How about these socks?", reply_to(0x43)),
        ]
        for text, attr in new:
            b.msgs.append([bmg_tool.encode(text), attr])
        b.save(dst / rel)
        out.append(rel)
    return out


FRUIT_FIRST = 0x518            # item_info index of the apple (item 0x1518); orange, pear, peach, cherry follow
FRUIT_STACK_FIRST = 0x56E      # first blank record: 5 fruits x counts 2..9 = 40 records, 0x56E..0x595
FRUIT_STACK_MAX = 9
FRUIT_PLURALS = {
    "ENG": ["apples", "oranges", "pears", "peaches", "cherries"],
    "FRN": ["pommes", "oranges", "poires", "pêches", "cerises"],
    "GER": ["Äpfel", "Orangen", "Birnen", "Pfirsiche", "Kirschen"],
    "ITA": ["mele", "arance", "pere", "pesche", "ciliegie"],
    "SPN": ["manzanas", "naranjas", "peras", "melocotones", "cerezas"],
}
FRUIT_STACK_ATTR = {"FRN": b"\xff\xff\x00", "GER": b"\xff\xff\x01"}   # as the turnip stacks; others ff ff ff


def fruit_stack_items(src: Path, dst: Path):
    """Fruit stacks (src/heap/fruit_stack.c): records 0x56E..0x595 = '2 apples' .. '9 cherries'.
    Each copies its fruit's record (icon, kind), with the price times the count; the names are plurals."""
    out = []
    for lang in LANGS:
        names = FRUIT_PLURALS.get(lang, FRUIT_PLURALS["ENG"])
        for fname, size in (("always.bin", 12), ("indoor.bin", 4), ("dma.bin", 20)):
            rel = table_path(src,"item_info",lang,fname)
            name_at = item_name_offset(src)        # regional attribute width
            if not (src / rel).exists():          # the US games (English only): no language folders, 2 attribute
                rel = Path("item_info") / fname   # bytes (the EU's first two), the name at +2
                name_at = 2
            b = bytearray((src / rel).read_bytes())
            assert len(b) == 0x600 * size, f"{rel}: unexpected size {len(b)}"
            for k in range(5):
                fruit = b[(FRUIT_FIRST + k) * size:(FRUIT_FIRST + k + 1) * size]
                for n in range(2, FRUIT_STACK_MAX + 1):
                    i = FRUIT_STACK_FIRST + k * 8 + n - 2
                    assert not any(b[i * size:(i + 1) * size]), f"{rel}: record 0x{i:X} is not blank"
                    rec = bytearray(fruit)
                    if fname == "always.bin":
                        rec[0:2] = (int.from_bytes(fruit[0:2], "little") * n).to_bytes(2, "little")
                    elif fname == "dma.bin":
                        name = f"{n} {names[k]}".encode("latin-1")
                        assert len(name) < size - name_at, name
                        rec[0:name_at] = FRUIT_STACK_ATTR.get(lang, b"\xff\xff\xff")[:name_at]
                        rec[name_at:] = name.ljust(size - name_at, b"\0")
                    b[i * size:(i + 1) * size] = rec
            (dst / rel).write_bytes(b)
            out.append(rel)
    return out


EXOTIC_NAMES = {
    "ENG": [("lemon", "lemons"), ("lychee", "lychees"), ("mango", "mangoes"),
            ("durian", "durians"), ("persimmon", "persimmons"), ("banana", "bananas")],
    "FRN": [("citron", "citrons"), ("litchi", "litchis"), ("mangue", "mangues"),
            ("durian", "durians"), ("kaki", "kakis"), ("banane", "bananes")],
    "GER": [("Zitrone", "Zitronen"), ("Litschi", "Litschis"), ("Mango", "Mangos"),
            ("Durian", "Durian"), ("Kaki", "Kakis"), ("Banane", "Bananen")],
    "ITA": [("limone", "limoni"), ("litchi", "litchi"), ("mango", "manghi"),
            ("durian", "durian"), ("caco", "cachi"), ("banana", "banane")],
    "SPN": [("limón", "limones"), ("lichi", "lichis"), ("mango", "mangos"),
            ("durián", "durianes"), ("caqui", "caquis"), ("plátano", "plátanos")],
}


for _lang,_fig in {'ENG':('fig','figs'),'FRN':('figue','figues'),'GER':('Feige','Feigen'),'ITA':('fico','fichi'),'SPN':('higo','higos')}.items():
    EXOTIC_NAMES[_lang].append(_fig)


def shell_stack_items(src: Path, dst: Path):
    """Nine native beach shells, eight stack sizes each (items 1618..165F)."""
    out=[]
    for lang in LANGS:
        for fname,size in (("always.bin",12),("indoor.bin",4),("dma.bin",20)):
            rel=table_path(src,'item_info',lang,fname)
            data=bytearray((dst/rel).read_bytes())
            vanilla=(src/rel).read_bytes()
            assert len(data)==0x600*size
            data.extend(bytes(0x60*size))
            for kind in range(9):
                single=vanilla[(0x554+kind)*size:(0x555+kind)*size]
                for count in range(2,10):
                    index=0x618+kind*8+count-2
                    assert not any(data[index*size:(index+1)*size]),(rel,index)
                    rec=bytearray(single)
                    if fname=='always.bin':
                        rec[:2]=(int.from_bytes(single[:2],'little')*count).to_bytes(2,'little')
                    elif fname=='dma.bin':
                        # The icon carries the quantity; retain the full native,
                        # localized name instead of truncating it to prefix a count.
                        rec[:item_name_offset(src)]=FRUIT_STACK_ATTR.get(lang,b'\xff\xff\xff')[:item_name_offset(src)]
                    data[index*size:(index+1)*size]=rec
            (dst/rel).write_bytes(data);out.append(rel)
    return out


def exotic_fruit_items(src: Path, dst: Path):
    out = []
    for lang, names in EXOTIC_NAMES.items():
        if lang not in languages(src):continue
        refs = (0x51A, 0x51C, 0x51B, 0x518, 0x519, 0x548, 0x51C)
        for fname, size in (("always.bin", 12), ("indoor.bin", 4), ("dma.bin", 20)):
            rel = table_path(src,"item_info",lang,fname)
            data = bytearray((dst / rel).read_bytes())
            vanilla = (src / rel).read_bytes()
            for species, (ref, (single, plural)) in enumerate(zip(refs, names)):
                for n in range(1, 10):
                    i = 0x598 + species * 9 + n - 1
                    assert not any(data[i*size:(i+1)*size]), (rel, i)
                    rec = bytearray(vanilla[ref*size:(ref+1)*size])
                    if fname == "always.bin":
                        rec[:2] = (2000 * n).to_bytes(2, "little")
                    elif fname == "dma.bin":
                        name = (single if n == 1 else f"{n} {plural}").encode("latin-1")
                        if n > 1:
                            rec[:item_name_offset(src)] = FRUIT_STACK_ATTR.get(lang, b"\xff\xff\xff")[:item_name_offset(src)]
                        rec[item_name_offset(src):] = name.ljust(size - item_name_offset(src), b"\0")
                    data[i*size:(i+1)*size] = rec
            (dst / rel).write_bytes(data)
            out.append(rel)
    return out


def museum_batch_text(src: Path, dst: Path):
    messages = {
        "ENG": [
            "{7:4}Hoo! That's quite a lot\nof fossils! I've identified\nevery one of them.\nI'd be delighted to exhibit\nany we don't have. For now,\nI'll return them to you!",
            "{7:14}Hoo! Thank you for your\ngenerous donation. I'll put\nthese on display!",
            "{7:0}I've accepted the pieces\nwe can display. The rest\nare yours to keep, hoo!",
            "{7:0}I'm afraid we can't exhibit\nany of these. Here they\nare, safe and sound!",
            "{7:0}There aren't any fossils\nfor me to identify here.\nI'll return these to you!",
        ],
        "SPN": [
            "{7:4}¡Menuda colección de\nfósiles! Ya he identificado\ntodos los que me has dado.\nMe encantaría exponer los\nque nos falten. De momento,\n¡te los devuelvo, uhú!",
            "{7:14}¡Muchas gracias por la\ndonación! Pondré estas\npiezas en exposición, ¡uhú!",
            "{7:0}Me quedo con las piezas\nque podemos exponer.\nEl resto te lo devuelvo.",
            "{7:0}Lo siento, no podemos\nexponer ninguna de estas\npiezas. Aquí las tienes.",
            "{7:0}Aquí no hay ningún fósil\nque pueda identificar.\nTe devuelvo lo que me diste.",
        ],
    }
    out = []
    for lang in LANGS:
        rel = Path("script") / lang / "message" / "sp" / "npc" / "owl_.bmg"
        b = bmg_tool.Bmg(src / rel)
        assert len(b.msgs) == 0xEB, f"{rel}: expected 0xEB messages, found {len(b.msgs)}"
        attr = bytearray(b.msgs[0x0F][1])
        for text in messages.get(lang, messages["ENG"]):
            b.msgs.append([bmg_tool.encode(text), bytes(attr)])
        # Intermediate comments must not select a native return or farewell.
        comment_attr = bytearray(b.msgs[0xEB][1]); comment_attr[4] = 0xFF
        b.msgs[0xEB][1] = bytes(comment_attr)
        # Keep the localized named reply; our continuation returns the fossil.
        single_attr = bytearray(b.msgs[0x1B][1])
        single_attr[4] = 0xFF  # continuation owns the return animation
        b.msgs.append([bytes(b.msgs[0x1B][0]), bytes(single_attr)])
        # Exact refused count, without a shared numeric substitution that could
        # be overwritten by the fossil-name formatter.
        partial = {
            "ENG": "{7:0}Hoo! I've put the new\npieces on display. These\n%d must return to you.\nWe already have them, or\ncannot exhibit them here.\nThank you for thinking of us!",
            "SPN": "{7:0}¡Uhú! Ya he expuesto\nlas piezas nuevas. Estas\n%d te las devuelvo.\nYa las tenemos o no\npodemos exponerlas aquí.\n¡Gracias por tu generosidad!",
            "FRN": "{7:0}Hou! Les nouvelles pièces\nsont exposées. Je te rends\nces %d objets.\nNous les avons déjà, ou\nne pouvons pas les exposer.\nMerci de penser à nous!",
            "GER": "{7:0}Huhu! Die neuen Stücke\nsind nun ausgestellt. Diese\n%d gebe ich dir zurück.\nWir haben sie schon oder\nkönnen sie nicht ausstellen.\nDanke für deine Spende!",
            "ITA": "{7:0}Uhuh! I nuovi esemplari\nsono esposti. Ti restituisco\nquesti %d oggetti.\nLi abbiamo già, oppure\nnon possiamo esporli qui.\nGrazie per il pensiero!",
        }
        # Never occupy the FE/FF control IDs. A partial tray returns at most 14.
        b.msgs[0xED] = [bmg_tool.encode(partial[lang] % 14), bytes(attr)]
        for count in range(1,14):
            b.msgs.append([bmg_tool.encode(partial[lang] % count), bytes(attr)])
        b.save(dst / rel)
        out.append(rel)
    return out


def fruit_menu_text(src: Path, dst: Path):
    labels = {
        "ENG": ("Eat one", "Split one"),
        "FRN": ("En manger un", "En séparer un"),
        "GER": ("Eins essen", "Eins abteilen"),
        "ITA": ("Mangiane uno", "Separane uno"),
        "SPN": ("Comer una", "Separar una"),
    }
    out = []
    for lang in LANGS:
        rel = Path("script") / lang / "2d" / "2d_menu.bmg"
        b = bmg_tool.Bmg(src / rel)
        assert len(b.msgs) == 0xF5, f"{rel}: expected 0xF5 messages, found {len(b.msgs)}"
        extra={'ENG':'Send to storage','SPN':'Enviar al trastero','FRN':'Ranger chez moi','GER':'Ins Hauslager','ITA':'Invia al deposito'}
        b.msgs.extend([bmg_tool.encode(label), b.msgs[5][1]] for label in labels[lang]+(extra[lang],))
        b.save(dst / rel)
        out.append(rel)
    return out


def _extend_nitro_dict(data, start, additions):
    """Keep stock entries and insert new names into the Nitro Patricia tree."""
    rows = dict_names(data, start)
    size = struct.unpack_from("<H", data, start + 6)[0]
    unit = struct.unpack_from("<H", data, start + size)[0]
    names = [name.encode("ascii").ljust(16, b"\0") for name, _ in rows]
    entries = [data[pos:pos + unit] for _, pos in rows]
    nodes = [list(data[i:i + 4]) for i in range(start + 8, start + size, 4)]
    assert len(nodes) == len(names) + 1

    def path(name, bit):
        return 1 + ((name[bit // 8] >> (bit % 8)) & 1)

    def descend(name, stop=-1):
        parent, direction = 0, 1
        child = nodes[parent][direction]
        while nodes[parent][0] > nodes[child][0] > stop:
            parent = child
            direction = path(name, nodes[child][0])
            child = nodes[parent][direction]
        return parent, direction, child

    for name, entry in additions:
        name = name.ljust(16, b"\0")
        assert name not in names and len(entry) == unit
        _, _, leaf = descend(name)
        delta = int.from_bytes(name, "little") ^ int.from_bytes(names[nodes[leaf][3]], "little")
        bit = delta.bit_length() - 1
        parent, direction, child = descend(name, bit)
        node = [bit, child, child, len(names)]
        node[path(name, bit)] = len(nodes)
        nodes[parent][direction] = len(nodes)
        nodes.append(node)
        names.append(name)
        entries.append(entry)

    for i, name in enumerate(names):
        assert nodes[descend(name)[2]][3] == i
    head = 8 + 4 * len(nodes)
    names_off = 4 + unit * len(entries)
    return (struct.pack("<BBHHH", 0, len(entries), head + names_off + 16 * len(entries), 8, head)
            + b"".join(map(bytes, nodes)) + struct.pack("<HH", unit, names_off)
            + b"".join(entries) + b"".join(names))


def _attic_texture_slots(data, standard):
    """Add the native carpet/wallpaper copy targets, preserving the original attic art."""
    t, s = find_tex0(data), find_tex0(standard)
    h = bytearray(data[t:t + 0x3C])
    plain_count, td = struct.unpack_from("<HH", h, 0x0C)
    plain_at, = struct.unpack_from("<I", h, 0x14)
    comp_at, index_at = struct.unpack_from("<II", h, 0x24)
    pal_count, _, pd = struct.unpack_from("<HHH", h, 0x30)
    pal_at, = struct.unpack_from("<I", h, 0x38)
    assert td == 0x3C and plain_at + 8 * plain_count == comp_at
    assert t + pal_at + pal_count * 8 == len(data)
    plain = bytearray(data[t + plain_at:t + comp_at])
    palettes = bytearray(data[t + pal_at:])
    tex_add, pal_add = [], []
    std_pd, = struct.unpack_from("<H", standard, s + 0x34)
    std_tex = dict(dict_names(standard, s + 0x3C))
    std_pal = dict(dict_names(standard, s + std_pd))
    std_plain_at, = struct.unpack_from("<I", standard, s + 0x14)
    std_pal_at, = struct.unpack_from("<I", standard, s + 0x38)
    for name, width, height in (("dummy_floor", 128, 128), ("dummy_wall", 64, 128)):
        tex_param, dims = struct.unpack_from("<II", standard, std_tex[name])
        assert ((tex_param >> 26) & 7, 8 << ((tex_param >> 20) & 7),
                8 << ((tex_param >> 23) & 7)) == (3, width, height)
        tex_add.append((name.encode(), struct.pack("<II", (tex_param & 0xFFFF0000) | (len(plain) // 8), dims)))
        pos = s + std_plain_at + (tex_param & 0xFFFF) * 8
        plain.extend(standard[pos:pos + width * height // 2])
        offset, flags = struct.unpack_from("<HH", standard, std_pal[name + "_pl"])
        assert not flags & 1 and len(palettes) % 16 == 0
        pal_add.append(((name + "_pl").encode(), struct.pack("<HH", len(palettes) // 8, flags)))
        pos = s + std_pal_at + offset * 8
        palettes.extend(standard[pos:pos + 32])
    tex_dict = _extend_nitro_dict(data, t + td, tex_add)
    pal_dict = _extend_nitro_dict(data, t + pd, pal_add)
    new_pd = len(h) + len(tex_dict)
    new_plain = new_pd + len(pal_dict)
    new_comp = new_plain + len(plain)
    new_pal = new_comp + pal_at - comp_at
    struct.pack_into("<I", h, 4, new_pal + len(palettes))
    struct.pack_into("<H", h, 0x0C, len(plain) // 8)
    struct.pack_into("<I", h, 0x14, new_plain)
    struct.pack_into("<II", h, 0x24, new_comp, new_comp + index_at - comp_at)
    struct.pack_into("<H", h, 0x30, len(palettes) // 8)
    struct.pack_into("<H", h, 0x34, new_pd)
    struct.pack_into("<I", h, 0x38, new_pal)
    result = bytearray(data[:t]) + h + tex_dict + pal_dict + plain + data[t + comp_at:t + pal_at] + palettes
    struct.pack_into("<I", result, 8, len(result))
    return result


def attic_surface_materials(src: Path, dst: Path):
    """Expose the attic materials to the native renderer and give it safe copy targets."""
    out = []
    standard = lz10((src / "bg/t256/1002.nsbtx").read_bytes())
    for model in ("1003", "1008"):
        model_rel = Path("bg/a256") / f"{model}.arc"
        tex_rel = Path("bg/t256") / f"{model}.nsbtx"
        data = lz10((src / model_rel).read_bytes())
        for old in (b"m_attic_floor", b"m_attic_wall"):
            # Leave the original texture bindings intact so an undecorated attic looks the same.
            name = old.ljust(16, b"\0")
            assert data.count(name) == 1, f"{model_rel}: expected one {old!r}"
            data = data.replace(name, old.replace(b"attic", b"dummy").ljust(16, b"\0"))
        (dst / model_rel).write_bytes(data)
        (dst / tex_rel).write_bytes(_attic_texture_slots(lz10((src / tex_rel).read_bytes()), standard))
        out.extend((model_rel, tex_rel))
    return out


def attic_phone_text(src: Path, dst: Path):
    """Extend the European phone menu, after the existing look menu edit."""
    out = []
    for lang in LANGS:
        rel = Path("script") / lang / "select" / "select2.bmg"
        b = bmg_tool.Bmg(dst / rel)
        labels = ("Ajustes del ático", "Quitar pared", "Quitar suelo", "Volver") if lang == "SPN" else (
            "Attic settings", "Remove wallpaper", "Remove flooring", "Back")
        for index, label in enumerate(labels, 25):
            assert b.msgs[index][0] == b"", (rel, index)
            b.msgs[index][0] = bmg_tool.encode(label)
        b.save(dst / rel)
        out.append(rel)

        rel = Path("script") / lang / "message" / "sp" / "etc" / "sequence1_.bmg"
        b = bmg_tool.Bmg(dst / rel)
        assert len(b.msgs) == 0x49, rel

        def next_message(index):
            attr = bytearray(b.msgs[16][1])
            attr[4] = index
            return bytes(attr)

        lines = (
            "¿Qué quieres cambiar\nen el ático?",
            "He restaurado la pared\noriginal del ático.",
            "He restaurado el suelo\noriginal del ático.",
            "Necesitas un hueco libre\nen los bolsillos.",
            "Ahí ya está puesto el\nrevestimiento original.",
            "No puedo cambiar el\nrevestimiento ahora.",
        ) if lang == "SPN" else (
            "What would you like to\nchange in the attic?",
            "The original wallpaper\nis back up.",
            "The original flooring\nis back down.",
            "You need an empty\npocket slot.",
            "The original covering\nis already in place.",
            "I can't change that\ncovering right now.",
        )
        for text, attr in zip(lines, [b.msgs[0x1F][1]] + [next_message(0x49)] * 5):
            b.msgs.append([bmg_tool.encode(text), attr])
        b.save(dst / rel)
        out.append(rel)
    return out


def design_page_text(src: Path, dst: Path):
    messages = {
        "ENG": ("Replacing this design also\nchanges where you've used it.\nPaste again to confirm.",
                "The design could not be saved.",
                "Choose a slot and press Y to\npaste this design. Then you\ncan use it."),
        "SPN": ("Al sustituir este diseño\ncambiará donde lo hayas usado.\nVuelve a pegar para confirmar.",
                "No se pudo guardar el diseño.",
                "Elige una casilla y pulsa Y\npara pegar el diseño.\nLuego podrás usarlo."),
        "FRN": ("Ce motif changera partout\noù il est utilisé. Colle-le\nencore pour confirmer.",
                "Échec de la sauvegarde.",
                "Choisis une case et appuie\nsur Y pour coller le motif.\nTu pourras ensuite l'utiliser."),
        "GER": ("Das Motiv ändert sich auch\nan seinen Einsatzorten. Erneut\neinfügen zum Bestätigen.",
                "Motiv konnte nicht sichern.",
                "Wähle ein Feld und drücke Y.\nDanach kannst du das Motiv\nverwenden."),
        "ITA": ("Cambierà anche il modello\ngià in uso. Incolla ancora\nper confermare.",
                "Impossibile salvare il modello.",
                "Scegli uno spazio e premi Y.\nPoi puoi usare il modello."),
    }
    for lang, lines in messages.items():
        if lang not in languages(src):continue
        rel = Path("script") / lang / "message/obj/etc/error_.bmg"
        msg = bmg_tool.Bmg(src / rel)
        assert len(msg.msgs) == 0x20
        msg.msgs.extend([[bmg_tool.encode(line), msg.msgs[4][1]] for line in lines])
        msg.save(dst / rel)
        yield rel


def design_brush(src: Path, dst: Path):
    """Register one held item and add brush art to the map of design buttons."""
    names = {"ENG": "paintbrush", "FRN": "pinceau", "GER": "Pinsel", "ITA": "pennello", "SPN": "pincel"}
    out = []
    for lang in LANGS:
        for file, size in (("always.bin", 12), ("dma.bin", 20)):
            rel = table_path(src,"item_info",lang,file)
            # Fruit stacks use the same files; keep the edits made before this patch.
            data = bytearray((dst / rel).read_bytes())
            start = 0x596 * size
            assert not any(data[start:start + size]), f"{rel}: brush record is already in use"
            if file == "always.bin":
                rec = bytearray(data[0x369 * size:0x36A * size])
                rec[0:2] = (80).to_bytes(2, "little")
            else:
                prefix = {"ENG": b"\x02\x00\xff", "FRN": b"\x02\x00\x01", "GER": b"\x03\x00\x01",
                          "ITA": b"\x02\x00\x01", "SPN": b"\x02\x00\x01"}[lang]
                rec = (prefix[:item_name_offset(src)] + names[lang].encode("ascii")).ljust(size, b"\0")
            data[start:start + size] = rec
            (dst / rel).write_bytes(data)
            out.append(rel)

    rel = Path("menu/desi/b_myd_bg.bch")
    chars = (src / rel).read_bytes()
    screen = (src / "menu/desi/b_myd_a_bg.bsc").read_bytes()
    assert len(chars) == 182 * 32 and len(screen) == 2048
    pixels = [[0] * 32 for _ in range(32)]
    for y in range(32):
        for x in range(32):
            cell, = struct.unpack_from("<H", screen, ((8 + y // 8) * 32 + 23 + x // 8) * 2)
            tx = (7 - x % 8) if cell & 0x400 else x % 8
            ty = (7 - y % 8) if cell & 0x800 else y % 8
            off = ((cell & 0x3ff) - 16) * 32 + ty * 4 + tx // 2
            pixels[y][x] = (chars[off] >> ((tx & 1) * 4)) & 15

    # Replace the outdoor floor glyph while keeping its button edges.
    for y in range(5, 27):
        pixels[y][5:27] = [pixels[y][4]] * 22
    rows = [
        "..................AA",
        ".................AAAA",
        "................AAABA",
        "...............AAABAA",
        "..............AAABAA.",
        ".............AAABAA..",
        "............AAABAA...",
        "...........AAABAA....",
        "..........AAABAA.....",
        ".........AAABAA......",
        "........CCCCAA.......",
        ".......CCDDCA........",
        "......CCDCCA.........",
        "....AAACCCA..........",
        "...AAEEACCA..........",
        "..AEEEAA.A...........",
        ".AAEEAA..............",
        ".AEEAA...............",
        "AAEAA................",
        "AAAA.................",
        "AAA..................",
    ]
    palette = {"A": 1, "B": 8, "C": 12, "D": 4, "E": 5}
    for y, row in enumerate(rows, 6):
        for x, color in enumerate(row, 6):
            if color != ".":
                pixels[y][x] = palette[color]
    brush_tiles = bytes(pixels[y][x] | (pixels[y][x + 1] << 4)
                        for tile_y in range(4) for tile_x in range(4)
                        for y in range(tile_y * 8, tile_y * 8 + 8)
                        for x in range(tile_x * 8, tile_x * 8 + 8, 2))
    def gallery_icon(kind):
        pixels = [[0] * 16 for _ in range(16)]
        for y in range(1, 15):
            for x in range(1, 15):
                if (x in (1, 14) and y in (1, 14)):
                    continue
                pixels[y][x] = 1 if x in (1, 14) or y in (1, 14) else 5
        def mark(x, y, ink=1):
            pixels[y][x] = ink
        if kind < 2:
            for y in range(4, 12):
                for x in range(4, 12):
                    dx = x-4 if kind == 0 else 11-x
                    if dx >= abs(y-8) and (dx < 4 or 6 <= y <= 9):
                        mark(x, y)
        elif kind < 6:
            glyphs = ("010110010010111", "110001010100111",
                      "110001010001110", "101101111001001")
            for i, pix in enumerate(glyphs[kind-2]):
                if pix == "1":
                    for y in range(2):
                        for x in range(2):
                            mark(5+2*(i%3)+x, 3+2*(i//3)+y)
        elif kind == 6:
            for oy, ox in ((4, 6), (6, 4)):
                for y in range(oy, oy+6):
                    for x in range(ox, ox+6):
                        mark(x, y, 1 if x in (ox, ox+5) or y in (oy, oy+5) else 8)
        else:
            for y in range(4, 13):
                for x in range(4, 12):
                    if y >= 6 or 6 <= x <= 9:
                        mark(x,y,1 if y in (4,6,12) or x in (4,11) else (8 if kind == 8 else 4))
        return bytes(pixels[y][x] | (pixels[y][x+1] << 4)
                     for ty in (0,8) for tx in (0,8)
                     for y in range(ty,ty+8) for x in range(tx,tx+8,2))

    (dst / rel).write_bytes(chars + brush_tiles + b"".join(gallery_icon(i) for i in range(9)))
    out.append(rel)
    return out


FILE_PATCHES = [look_menu_text, fruit_stack_items]
def public_projects_text(src: Path, dst: Path):
    """The civic counter supports at most five answers. Keep the stock
    donation/move prompts together in a second menu."""
    labels = {
        "ENG": ("Other services", "Public works", "What shall we work on?",
                "Build a bridge", "Demolish a project", "Build a campsite", "Back"),
        "SPN": ("Otros trámites", "Obras urbanas", "¿Qué obra quieres hacer?",
                "Construir puente", "Demoler una obra", "Construir camping", "Volver"),
        "FRN": ("Autres services", "Travaux publics", "Quels travaux ?",
                "Construire un pont", "Démolir un ouvrage", "Créer un camping", "Retour"),
        "GER": ("Mehr Dienste", "Bauprojekte", "Was sollen wir bauen?",
                "Brücke bauen", "Projekt abreißen", "Campingplatz bauen", "Zurück"),
        "ITA": ("Altri servizi", "Opere pubbliche", "Che lavori facciamo?",
                "Costruisci un ponte", "Demolisci un'opera", "Crea un campeggio", "Indietro"),
    }
    out = []
    for lang, (other, works, question, build, remove, camp, back) in labels.items():
        if lang not in languages(src):continue
        marker_name = {"ENG": "works gyroid", "SPN": "giroide de obras", "FRN": "gyroïde travaux",
                       "GER": "Bau-Gyroid", "ITA": "giroide lavori"}[lang]
        for name, size in (("always.bin", 12), ("indoor.bin", 4), ("dma.bin", 20)):
            item_rel = table_path(src,"item_info",lang,name)
            data = bytearray((dst / item_rel).read_bytes())
            a = 0x597 * size
            assert not any(data[a:a+size])
            record = bytearray(data[0x549 * size:0x54A * size])
            if name == "dma.bin":
                record[item_name_offset(src):] = marker_name.encode("latin-1").ljust(size-item_name_offset(src), b"\0")
            data[a:a+size] = record
            (dst / item_rel).write_bytes(data)
            out.append(item_rel)
        for name in ("ypelican_", "opelican_"):
            rel = Path("script") / lang / "message/sp/npc" / f"{name}.bmg"
            msg = bmg_tool.Bmg(src / rel)
            menu_attr = msg.msgs[52][1]
            extra_attr = msg.msgs[1][1]
            donation, move = msg.text(52).split(r"\n")[-3:-1]
            assert len(msg.msgs) <= 0xA0
            msg.msgs.extend([[b"", extra_attr] for _ in range(0xA0-len(msg.msgs))])
            for i in (4, 8, 28, 52, 93, 94, 99, 100):
                line = msg.text(i)
                for original, count in (("{2:7:3d49003501}", 5), ("{2:5:3d4901}", 3)):
                    if original not in line:
                        continue
                    head, body = line.split(original, 1)
                    opts = body.split(r"\n")
                    if opts[-1] == "":
                        opts.pop()
                    assert len(opts) == count + 1 and opts[0] == "", (rel, i)
                    if count == 5:
                        opts[3:5] = [other, works]
                        tag = "{2:7:3d49a1a001}"
                    else:
                        opts.insert(-1, works)
                        tag = "{2:6:3d49a001}"
                    msg.msgs[i][0] = bmg_tool.encode(head + tag + r"\n".join(opts))
                    break
                else:
                    raise ValueError((rel, i))
            if lang == "SPN":
                question = ("¡Una obra puede cambiar el pueblo!\n"
                            "Tú eliges el lugar y el giroide\nrecoge las aportaciones.")
                follow = ("¡Vamos! Guíame hasta el sitio.\n"
                          "Habla conmigo cuando lo veas\ny echaremos un vistazo."
                          if name == "ypelican_" else
                          "Vale, voy contigo. Avísame\ncuando encuentres el sitio.\n"
                          "Espero que quede cerca.")
                replies = (follow, "Ya hay una obra en marcha.\n¡Hasta los giroides descansan!",
                           "Deben quedar al menos dos\npuentes. ¡Piensa en los vecinos!",
                           "Ya tenemos camping.\n¡Una fogata nos basta!", "",
                           "", "Todavía no elegimos sitio.\n¿Qué hacemos?",
                           "Encargo cancelado.\n¡Guardo los planos!")
                pending = ("Retomar", "Cancelar encargo", back)
            else:
                question = ("A project can change our town!\n"
                            "You pick the site; the gyroid\ncollects the donations.")
                follow = ("Lead the way! When you find\na good spot, talk to me and\nwe'll take a look."
                          if name == "ypelican_" else
                          "Fine, I'll come along. Tell me\nwhen you find the spot.\nI hope it's close.")
                replies = (follow, "A project is already underway.\nEven gyroids need a break!",
                           "We need at least two bridges.\nThink of the neighbors!",
                           "We have a campsite.\nOne campfire is enough!", "",
                           "", "We haven't picked a spot.\nWhat shall we do?",
                           "Project canceled.\nI'll put the plans away!")
                pending = ("Resume", "Cancel project", back)
            replies = list(replies)
            replies[6] += "{2:5:020134}\n" + "\n".join(pending)
            services = other
            if lang == "ENG":
                if name == "ypelican_":
                    services = "{7:14}Of course!{1:0:0a00} What else can I\nhelp you with?{7:b}"
                    question = "{7:14}A {ff:0:08}public works project{ff:0:00}!{1:0:0a00}\nWhat a lovely way to make\nour town even nicer!{1:1}{7:0}You choose the spot, and\neveryone can donate Bells\nto the gyroid. Little by little!{1:1}{7:b}What would you like to build?"
                else:
                    services = "{7:0}Yes, more services.{1:0:0a00}\n{ff:0:04}(So much for a quiet shift.){ff:0:00}\n{7:b}What do you need?"
                    question = "{7:0}A {ff:0:08}public works project{ff:0:00}?{1:0:0f00}\nFine. Pick a spot and pay\nthe gyroid a bit at a time.{1:1}{ff:0:04}(At least I don't have to\ncarry all those bricks.){ff:0:00}{1:1}{7:b}So, what are we building?"
            if lang == "SPN":
                if name == "ypelican_":
                    services = "{7:14}¡Por supuesto!{1:0:0a00} ¿Qué otro\ntrámite deseas realizar?{7:b}"
                    question = ("{7:14}¡Qué buena idea!{1:0:0a00} Las\n{ff:0:08}obras urbanas{ff:0:00} nos ayudan a\nmejorar nuestro pueblo.{1:1}"
                                "{7:0}Tú eliges el lugar y todos\npodemos aportar bayas al\ngiroide. ¡Poquito a poco!{1:1}"
                                "{7:b}¿Qué te gustaría construir?")
                else:
                    services = "{7:0}Sí, hay más trámites.{1:0:0a00}\n{ff:0:04}(Y yo que esperaba acabar.){ff:0:00}\n{7:b}¿Qué necesitas?"
                    question = ("{7:0}¿Una {ff:0:08}obra urbana{ff:0:00}?{1:0:0f00} Vale.\nPuedes elegir el sitio y pagar\na plazos en el giroide.{1:1}"
                                "{ff:0:04}(Menos mal que no me toca\ncargar con los ladrillos.){ff:0:00}{1:1}"
                                "{7:b}Bueno, ¿qué vamos a hacer?")
            from civic_dialogue import works_intro, paginate
            question = works_intro(src, lang, name == "ypelican_")
            new = (
                (question + "{2:5:a2a334}" + r"\n" +
                 r"\n".join((build, remove, back)), menu_attr),
                (services + "{2:5:193534}" + r"\n" +
                 r"\n".join((donation, move, back)), menu_attr),
            )
            msg.msgs.extend([[bmg_tool.encode(paginate(src,line)), attrs] for line, attrs in new] +
                            [[bmg_tool.encode(paginate(src,line)), extra_attr] for line in replies])
            msg.save(dst / rel)
            out.append(rel)
        rel = Path("script") / lang / "message/sp/etc/sequence2_.bmg"
        msg = bmg_tool.Bmg(src / rel)
        assert len(msg.msgs) <= 0xA0
        attrs = bytes([0, 0, 0, 0, 0xFF, 0, 0, 0])
        msg.msgs.extend([[b"", attrs] for _ in range(0xA0-len(msg.msgs))])
        if lang == "SPN":
            prompts = ("Aquí se construiría un puente.\nCuesta 40.000 bayas.",
                       "Aquí se construiría el camping.\nCuesta 40.000 bayas.",
                       "Aquí se retiraría el puente.\nNo cuesta bayas.",
                       "Aquí se retiraría el camping.\nNo cuesta bayas.")
            choices = ("Confirmar", "Cancelar")
            replies = ("Aquí no se puede hacer la obra.", "La obra estará lista mañana.",
                       "Necesitas 40.000 bayas\nen el monedero.",
                       "Deben quedar al menos dos puentes.")
        else:
            prompts = ("Build a bridge here?\nIt costs 40,000 Bells.",
                       "Build a campsite here?\nIt costs 40,000 Bells.",
                       "Remove this bridge?\nDemolition is free.",
                       "Remove this campsite?\nDemolition is free.")
            choices = ("Confirm", "Cancel")
            replies = ("The project cannot go here.", "The work will be done tomorrow.",
                       "You need 40,000 Bells\nin your wallet.",
                       "The town needs at least\ntwo bridges.")
        if lang == "SPN":
            prompts = ("¿Te gusta aquí el puente?\nLa meta son 40.000 bayas.",
                       "¿Te gusta aquí el camping?\nLa meta son 40.000 bayas.") + prompts[2:]
            choices = ("Sí, aquí", "Seguir buscando")
            replies = ("Aquí no cabe la obra. Para el\npuente, busca otra orilla.",
                       "¡Hecho! Mañana retiramos\nla obra.", "No llevas tantas bayas.",
                       "Deben quedar dos puentes.")
        else:
            prompts = ("Like the bridge here?\nOur goal is 40,000 Bells.",
                       "Like the campsite here?\nOur goal is 40,000 Bells.") + prompts[2:]
            choices = ("Yes, here", "Keep looking")
            replies = ("The project won't fit here.\nTry another riverbank.",
                       "It's settled. We'll take it\ndown tomorrow.", "You don't have enough Bells.",
                       "The town needs two bridges.")
        for body in prompts:
            msg.msgs.append([bmg_tool.encode(body + "{2:4:ffff}\n" +
                                              "\n".join(choices)), attrs])
        msg.msgs.extend([[bmg_tool.encode(body), attrs] for body in replies])
        if lang == "SPN":
            empty, hello, chat = ("Hoy no hay nadie acampando.",
                                  "¡Hola! Soy {4:f}.\nQué a gusto se está aquí.",
                                  "Me encanta este pueblo.\n¡Me quedaría a vivir!")
            invite, full = ("¿Quieres que me mude aquí?", "El pueblo está lleno.\n¿Quién se mudaría?")
            options = ("Invitar", "Cancelar", "Que elija el visitante", "Quiero elegir", "Ver otros")
            select, confirm = "Elige un vecino.", "¿Confirmas que\n{4:f} se marche?"
            moving, changed, done = ("¡Hasta mañana! Ya preparo\nlas maletas.",
                                     "Ya no es posible ese cambio.",
                                     "¡Gracias! Me instalaré\nmañana.")
        else:
            empty, hello, chat = ("Nobody is camping today.", "Hi! I'm {4:f}.\nThis place is lovely.",
                                  "I like it here.\nI could stay for good!")
            invite, full = "Want me to move here?", "Your town is full.\nWho should move out?"
            options = ("Invite", "Cancel", "You choose randomly", "I'll choose", "See others")
            select, confirm = "Choose a resident.", "OK for {4:f}\nto move out?"
            moving, changed, done = ("See you tomorrow!\nI am packing up.",
                                     "That move isn't possible now.", "Thanks! I'll move in tomorrow.")
        yes, no, random, manual, more = options
        def camp_options(body, entries):
            return body + "{2:%d:%s}\n" % (2 + len(entries), "ff" * len(entries)) + "\n".join(entries)
        camping = (empty, hello, chat, camp_options(invite, (yes, no)),
                   camp_options(full, (random, manual, no)),
                   camp_options(select, ("-", "-", "-", more, no)),
                   camp_options(confirm, (yes, no)), moving, changed, done,
                   camp_options(select, ("-", "-", more, no)))
        msg.msgs.extend([[bmg_tool.encode(body), attrs] for body in camping])
        if lang == "SPN":
            work = (camp_options("¿Probamos aquí? ¡Tengo\nlos planos a mano!",
                                 ("Ver cómo queda", "Cancelar encargo", "Seguir buscando")),
                    camp_options("Faltan {4:f} bayas.\n¿Qué quieres aportar?",
                                 ("Aportar bayas", "Cancelar obra", "Ahora no")),
                    "¡Sitio reservado! Habla con\nel giroide para aportar bayas.",
                    "¡Gracias! Ya solo faltan\n{4:f} bayas.",
                    "Encargo cancelado.\n¡Guardo los planos!",
                    "Algo estorba en la zona.\n¡No he cobrado nada!",
                    "¡Meta alcanzada! La obra\nestará lista mañana.")
        else:
            work = (camp_options("Shall we try here? I've got\nthe plans right here!",
                                 ("Preview here", "Cancel project", "Keep looking")),
                    camp_options("{4:f} Bells to go!\nHow much can you give?",
                                 ("Make a donation", "Cancel project", "Not now")),
                    "Site reserved! Talk to the\ngyroid to make a donation.",
                    "Thanks! Only {4:f} Bells\nleft to go!",
                    "Project canceled.\nI'll put the plans away!",
                    "Something is in the way.\nI didn't charge you!",
                    "Goal reached! The project\nwill be ready tomorrow.")
        escort = {
            "SPN": "Guíame hasta el sitio que\nquieras. Cuando lleguemos,\nhabla conmigo y saco el plano.",
            "ENG": "Lead me to your chosen spot.\nOnce we're there, talk to me\nand I'll get out the plans.",
            "FRN": "Conduis-moi jusqu'au site.\nParle-moi sur place et je\nsortirai les plans.",
            "GER": "Führ mich zur Baustelle.\nSprich mich dort an, dann\nhole ich die Pläne heraus.",
            "ITA": "Portami nel posto che vuoi.\nQuando arriviamo, parlami\ne tirerò fuori i progetti.",
        }[lang]
        if lang == "SPN":
            work += (escort, camp_options("¿Cancelar la obra? Te devuelvo\nlas bayas aportadas.",
                                         ("Cancelar obra", "Continuar")),
                     "Obra cancelada. Aquí tienes\nlas bayas que aportaste.",
                     "No te caben las bayas. Haz sitio\nen el monedero y vuelve.",
                     "Si quieres hacer otra obra,\nven a hablar conmigo.\n¡Aquí guardo los planos!")
        else:
            work += (escort, camp_options("Cancel the project? I'll return\nyour donations.",
                                         ("Cancel project", "Keep it")),
                     "Project canceled. Here's\nyour donation back.",
                     "Your wallet is too full.\nMake room and come back.",
                     "If you want to start another\nproject, come talk to me.\nI will keep the plans here!")
        msg.msgs.extend([[bmg_tool.encode(body), attrs] for body in work])
        for idx in (*range(160,168), *range(179,191)):
            msg.msgs[idx][0] = bmg_tool.encode(paginate(src,msg.text(idx)))
        msg.save(dst / rel)
        out.append(rel)
    return out


def campsite_tent_texture(tex, shared_palette):
    """Convert the tent's 4x4 textures to small indexed images for town VRAM."""
    from collections import Counter
    u16 = lambda off: struct.unpack_from("<H", tex, off)[0]
    u32 = lambda off: struct.unpack_from("<I", tex, off)[0]
    image, indices = u32(0x24), u32(0x28)
    td, pd = u16(0x0e), u32(0x34)
    prefix = bytearray(tex[:image])
    tiles, counts = [], Counter()
    for _, entry in dict_names(tex, td):
        param = u32(entry)
        assert (param >> 26) & 7 == 5
        offset = (param & 0xffff) * 8
        w, h = 8 << ((param >> 20) & 7), 8 << ((param >> 23) & 7)
        colors = []
        for z in range(0, h, 2):
            for x in range(0, w, 2):
                tile = (z // 4) * (w // 4) + x // 4
                mode = u16(indices + offset // 2 + tile * 2)
                row = u32(image + offset + tile * 4)
                n = (row >> (((z % 4) * 4 + x % 4) * 2)) & 3
                palette = (mode & 0x3fff) * 4
                color_at = lambda off: struct.unpack_from("<H", shared_palette, palette + off)[0]
                rule = mode >> 14
                if n == 3 and rule < 2:
                    colors.append(None)
                    continue
                if n < 2 or rule in (0, 2):
                    color = color_at(2 * n) & 0x7fff
                else:
                    a, b = color_at(0), color_at(2)
                    w1 = 4 if rule == 1 else (5 if n == 2 else 3)
                    color = sum((((a >> k & 31) * w1 + (b >> k & 31) * (8-w1)) // 8) << k
                                for k in (0, 5, 10))
                counts[color] += 1
                colors.append(color)
        tiles.append((entry, param, w, h, colors))
    colors = [c for c, _ in counts.most_common(15)]
    pixels = bytearray()
    indexed = {c: 1 + min(range(len(colors)), key=lambda j: sum(
        ((c >> k & 31) - (colors[j] >> k & 31)) ** 2 for k in (0, 5, 10))) for c in counts}
    for entry, param, w, h, raster in tiles:
        reduced = ((param & 0xc00f0000) | (len(pixels) // 8) | (3 << 26) | (1 << 29)
                   | (((param >> 20 & 7)-1) << 20) | (((param >> 23 & 7)-1) << 23))
        struct.pack_into("<II", prefix, entry, reduced, (w // 2) | (h // 2 << 11))
        n = [indexed[c] if c is not None else 0 for c in raster]
        pixels.extend(a | (b << 4) for a, b in zip(n[::2], n[1::2]))
    pal = struct.pack("<16H", 0, *colors, *([0] * (15-len(colors))))
    for _, e in dict_names(tex, pd):
        struct.pack_into("<H", prefix, e, 0)
    struct.pack_into("<I", prefix, 4, len(prefix) + len(pixels) + len(pal))
    struct.pack_into("<H", prefix, 0x0c, len(pixels)//8)
    struct.pack_into("<I", prefix, 0x14, len(prefix))
    struct.pack_into("<H", prefix, 0x1c, 0)
    struct.pack_into("<H", prefix, 0x30, len(pal)//8)
    struct.pack_into("<I", prefix, 0x38, len(prefix)+len(pixels))
    return prefix + pixels + pal


def campsite_models(src: Path, dst: Path):
    """Give the campsite its own copy of the stock small event tent."""
    out = []
    for season in "sw":
        base = Path("str/arc/18") / f"str18{season}"
        arc = lz10((src / base.with_suffix(".arc")).read_bytes())
        assert arc[:4] == b"NARC"
        fat = struct.unpack_from("<I", arc, 0x14)[0]
        assert arc[0x10 + fat:0x14 + fat] == b"BTNF"
        image = 0x10 + fat + struct.unpack_from("<I", arc, 0x14 + fat)[0]
        assert arc[image:image + 4] == b"GMIF"
        start, end = struct.unpack_from("<II", arc, 0x34)
        bmd = arc[image + 8 + start:image + 8 + end]
        assert bmd[:4] == b"BMD0"
        mdl_at = struct.unpack_from("<I", bmd, 16)[0]
        mdl_len = struct.unpack_from("<I", bmd, mdl_at + 4)[0]
        mdl = bmd[mdl_at:mdl_at + mdl_len]
        btx = lz10((src / base.with_suffix(".nsbtx")).read_bytes())
        tex_at = struct.unpack_from("<I", btx, 16)[0]
        shared = lz10((src / f"str/house_pl/house_pl_{season}.nsbtx").read_bytes())
        shared = shared[find_tex0(shared):]
        palettes = struct.unpack_from("<I", shared, 0x38)[0]
        tex = campsite_tent_texture(btx[tex_at:], shared[palettes:])
        assert mdl[:4] == b"MDL0" and tex[:4] == b"TEX0"
        path = base.with_name(f"camp{season}.nsbmd")
        header = bytearray(bmd[:16])
        struct.pack_into("<IHH", header, 8, 24 + len(mdl) + len(tex), 16, 2)
        (dst / path).write_bytes(header + struct.pack("<II", 24, 24 + len(mdl)) + mdl + tex)
        out.append(path)
    return out


def taxi_fruit_text(src: Path, dst: Path):
    labels = {'ENG': ('{7:30}Tell me, matey. What fruit\nwould ye take out to sea?{2:7:ffffffffff}\nAny fruit\nApple\nOrange\nPear\nMore fruit', '{7:30}Tell me, matey. What fruit\nwould ye take out to sea?{2:7:ffffffffff}\nPeach\nCherry\nLemon\nFig\nBack'), 'SPN': ('{7:30}Oye, grumete. \xbfQu\xe9 fruta\nte llevar\xedas a alta mar?{2:7:ffffffffff}\nCualquiera me gusta\nManzana\nNaranja\nPera\nM\xe1s frutas', '{7:30}Oye, grumete. \xbfQu\xe9 fruta\nte llevar\xedas a alta mar?{2:7:ffffffffff}\nMelocot\xf3n\nCereza\nLim\xf3n\nHigo\nVolver'), 'FRN': ('{7:30}Dis, moussaillon, quel fruit\nemporterais-tu en mer ?{2:7:ffffffffff}\nPeu importe\nPomme\nOrange\nPoire\nAutres fruits', '{7:30}Dis, moussaillon, quel fruit\nemporterais-tu en mer ?{2:7:ffffffffff}\nP\xeache\nCerise\nCitron\nFigue\nRetour'), 'GER': ('{7:30}Sag mal, Matrose, welches\nObst n\xe4hmst du mit auf See?{2:7:ffffffffff}\nAlles schmeckt\nApfel\nOrange\nBirne\nMehr Obst', '{7:30}Sag mal, Matrose, welches\nObst n\xe4hmst du mit auf See?{2:7:ffffffffff}\nPfirsich\nKirsche\nZitrone\nFeige\nZur\xfcck'), 'ITA': ('{7:30}Dimmi, mozzo, che frutto\nporteresti in alto mare?{2:7:ffffffffff}\nMi piacciono tutti\nMela\nArancia\nPera\nAltra frutta', '{7:30}Dimmi, mozzo, che frutto\nporteresti in alto mare?{2:7:ffffffffff}\nPesca\nCiliegia\nLimone\nFico\nIndietro')}
    intros = {
        "SPN": "{7:30}¡Arrr! Con tanta lluvia,\neste taxi acabará flotando\nmar adentro...\n{7:30}Si acabamos en una isla\ndesierta, ¿qué fruta comerías\ntodos los días, grumete?",
        "ENG": "{7:30}Yarr! With all this rain,\nme cab'll end up floatin'\nout to sea...\n{7:30}If we wash up on a desert\nisland, what fruit would ye\neat every day, matey?",
        "FRN": "{7:30}Ohé ! Avec toute cette pluie,\nmon taxi va finir par flotter\nen pleine mer...\n{7:30}Si on échoue sur une île\ndéserte, quel fruit mangerais-\ntu chaque jour, moussaillon ?",
        "GER": "{7:30}Arrr! Bei all dem Regen\ntreibt mein Taxi bald\naufs offene Meer...\n{7:30}Wenn wir auf einer einsamen\nInsel stranden: Welches Obst\äßest du jeden Tag, Matrose?",
        "ITA": "{7:30}Arrr! Con tutta questa pioggia,\nil mio taxi finirà per\ngalleggiare in mare...\n{7:30}Se finiamo su un'isola\ndeserta, che frutto mangeresti\nogni giorno, mozzo?",
    }
    for lang, pages in labels.items():
        if lang not in languages(src):continue
        pages=tuple(intros[lang]+"{2:7:"+page.split("{2:7:",1)[1] for page in pages)
        # Additional fruit is paused: second page offers peach, cherry, back.
        parts=pages[1].split("\n")
        pages=(pages[0], "\n".join(parts[:-3]+[parts[-1]]).replace("{2:7:ffffffffff}","{2:7:ffffff}"))
        rel = Path("script") / lang / "message/sp/etc/sequence3_.bmg"
        msg = bmg_tool.Bmg(src / rel)
        assert len(msg.msgs) == 0x33, (rel, len(msg.msgs))
        attrs = msg.msgs[0x1f][1]
        msg.msgs.append([b"", attrs])
        msg.msgs.extend([[bmg_tool.encode(page), attrs] for page in pages])
        msg.save(dst / rel)
        yield rel


def works_models(src: Path, dst: Path):
    """Build small standalone models for the clerk, fence and contribution point."""
    out = []
    for name, source in (("worksday", "pga"), ("worksnight", "pgb")):
        rel = Path("npc_sp/model") / (name + ".nsbmd")
        data = lz10((src / "npc_sp/model" / (source + ".nsbmd")).read_bytes())
        assert find_tex0(data) is not None
        (dst / rel).write_bytes(data)
        out.append(rel)
    # Speech is a jaw layer in the original game. Bake that joint into
    # the idle resource for the escort's single-animation renderer.
    anim = src / "anm"
    idle = lz10((anim / "0/0.nsbca").read_bytes())
    walk = lz10((anim / "0/1.nsbca").read_bytes())
    speech = lz10((anim / "10/323.nsbca").read_bytes())
    jnt = 0x44
    for data in (idle, walk, speech):
        assert data[jnt:jnt + 4] == b"J\0AC"
        assert struct.unpack_from("<H", data, jnt + 6)[0] == 20
    track_entry = jnt + 20 + 2*17
    jaw = jnt + struct.unpack_from("<H", speech, track_entry)[0]
    assert struct.unpack_from("<HBB", speech, jaw) == (0x3a38, 0, 17)
    flags, keys = struct.unpack_from("<II", speech, jaw+16)
    assert flags == 12 << 16
    speech_pivot, speech_matrix = struct.unpack_from("<II", speech, jnt+12)
    idle_pivot, idle_matrix = struct.unpack_from("<II", idle, jnt+12)
    bank = idle[jnt+idle_pivot:jnt+idle_matrix]
    n_pivots = len(bank)//6
    bank = bank[:6*n_pivots] + speech[jnt+speech_pivot:jnt+speech_matrix]
    refs = struct.unpack_from("<12H", speech, jnt+keys)
    assert all(ref & 0x8000 and (ref & 0x7fff) < (speech_matrix-speech_pivot)//6
               for ref in refs)
    talking = bytearray(idle)
    new_pivot = len(talking)-jnt
    talking.extend(bank)
    talking.extend(bytes(-len(talking)%4))
    new_track = len(talking)-jnt
    talking.extend(speech[jaw:jaw+20])
    talking.extend(struct.pack("<I", new_track+24))
    talking.extend(struct.pack("<12H", *(ref+n_pivots for ref in refs)))
    struct.pack_into("<I", talking, 8, len(talking))
    struct.pack_into("<I", talking, 0x18, len(talking)-0x14)
    struct.pack_into("<H", talking, jnt+4, 12)
    struct.pack_into("<I", talking, jnt+12, new_pivot)
    struct.pack_into("<H", talking, track_entry, new_track)
    rel = Path("anm/0/workstalk.nsbca")
    (dst / rel).write_bytes(talking)
    out.append(rel)
    for name, model in (("worksfence", 0x08e), ("worksgyroid", 0x5a2)):
        root = Path("ftr") / str(model >> 8) / str(model >> 4 & 15) / f"{model:04x}"
        archive = lz10((src / root.with_suffix(".arc")).read_bytes())
        bmd_at = archive.index(b"BMD0")
        bmd = archive[bmd_at:bmd_at + struct.unpack_from("<I", archive, bmd_at + 8)[0]]
        btx = lz10((src / root.with_suffix(".nsbtx")).read_bytes())
        tex_at = find_tex0(btx)
        tex = btx[tex_at:tex_at + struct.unpack_from("<I", btx, tex_at + 4)[0]]
        mdl_at = struct.unpack_from("<I", bmd, 16)[0]
        mdl = bmd[mdl_at:mdl_at + struct.unpack_from("<I", bmd, mdl_at + 4)[0]]
        rel = Path("npc_sp/model") / (name + ".nsbmd")
        header = bytearray(bmd[:16])
        struct.pack_into("<IHH", header, 8, 24 + len(mdl) + len(tex), 16, 2)
        (dst / rel).write_bytes(header + struct.pack("<II", 24, 24 + len(mdl)) + mdl + tex)
        out.append(rel)
    return out


def storage_catalog_text(src,dst):
    for lang in LANGS:
        rel=Path('script')/lang/'2d/2d_menu.bmg'
        msg=bmg_tool.Bmg(dst/rel if (dst/rel).exists() else src/rel)
        assert len(msg.msgs)==0xF8
        msg.msgs.append([bmg_tool.encode({'ENG':'tab','SPN':'pest.','FRN':'ong.','GER':'Kat.','ITA':'cat.'}[lang]),msg.msgs[0xB8][1]])
        msg.save(dst/rel)
        yield rel


EU_FILE_PATCHES = [toolwheel_files, calendar_files, storage_files, design_use_files, museum_batch_text, fruit_menu_text, attic_surface_materials,
                   attic_phone_text, design_brush, design_page_text, public_projects_text, ambassador_files, campsite_models,
                   exotic_fruit_items, shell_stack_items, taxi_fruit_text, works_models, exotic_fruit_models, storage_catalog_text]

from barrier_files import barrier_files
EU_FILE_PATCHES.append(barrier_files)

from ordinance_files import ordinance_files
EU_FILE_PATCHES.append(ordinance_files)

from glowing_spot_files import glowing_spot_files
EU_FILE_PATCHES.append(glowing_spot_files)

from crop_files import crop_items,crop_atlas,crop_shop_text,crop_seed_tool,crop_inventory_icons
EU_FILE_PATCHES.extend([crop_items,crop_atlas,crop_shop_text,crop_seed_tool,crop_inventory_icons])

from seed_visitor_files import seed_visitor_files
EU_FILE_PATCHES.append(seed_visitor_files)

from outdoor_sound_files import outdoor_sound_files
EU_FILE_PATCHES.append(outdoor_sound_files)
