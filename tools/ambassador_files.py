from region_resources import languages, table_path
"""Editable seeded destination catalog and the native program's dialogue."""
import csv,struct
from pathlib import Path
import bmg_tool
ROOT=Path(__file__).resolve().parent.parent

def catalog(path):
    rows=[];ids=set();names=set();seeds=set()
    with path.open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f,delimiter=";"):
            i,seed,v=int(row["id"]),int(row["seed"],0),int(row["layout_version"])
            name=row["name"].encode("ascii")
            if not 0<i<65536 or not 0<seed<2**32 or v!=1 or not 1<=len(name)<=8 or any(c<32 or c>126 for c in name) or i in ids or name in names or seed in seeds:
                raise ValueError(f"Invalid or repeated destination: {row}")
            ids.add(i);names.add(name);seeds.add(seed)
            rows.append((i,v,seed,name))
    if len(rows)!=50: raise ValueError("The destination catalog must contain 50 towns")
    return b"AMB1"+struct.pack("<HH",50,1)+b"".join(struct.pack("<HHI9s3x",*r) for r in sorted(rows))

def ambassador_files(src,dst):
    out=[]
    rel=Path("menu/bbs/ambtown.bin")
    (dst/rel).parent.mkdir(parents=True,exist_ok=True)
    (dst/rel).write_bytes(catalog(ROOT/"translations/ambassador_towns.csv"));out.append(rel)
    with (ROOT/"translations/ambassador_letters.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f,delimiter=";"))
    if [r["part"] for r in rows]!=["header","body","footer","invite_header","invite_body","invite_footer"]: raise ValueError("Expected header/body/footer")
    attrs=bmg_tool.unwrap((src/"font/fontA_attr.bin").read_bytes())
    glyphs={struct.unpack_from("<H",attrs,i)[0]:i//4 for i in range(0,len(attrs),4)}
    data=b""
    for row,limit in zip(rows[:3],[12,64,16]):
        text=row["text"]
        if not text or len(text)>limit or any(ord(c)<32 or ord(c)>126 for c in text):
            raise ValueError(f"Letter {row['part']}: use 1..{limit} printable ASCII characters")
        data+=b"".join(struct.pack("<H",glyphs[ord(c)]) for c in text).ljust(limit*2,b"\0")
    rel=Path("menu/bbs/ambmail.bin");(dst/rel).write_bytes(data);out.append(rel)
    rel=Path("menu/bbs/ambinvite.bin")
    text=[r["text"] for r in rows[3:]]
    for t,n in zip(text,[12,64,16]):
        if not t or len(t)>n or any(ord(c)<32 or ord(c)>126 for c in t): raise ValueError("Invalid invitation text")
    (dst/rel).write_bytes(b"".join(b"".join(struct.pack("<H",glyphs[ord(c)]) for c in t).ljust(n*2,b"\0") for t,n in zip(text,[12,64,16])));out.append(rel)
    for lang in languages(src):
        for name in ["ypelican_","opelican_"]:
            rel=Path("script")/lang/"message/sp/npc"/(name+".bmg")
            msg=bmg_tool.Bmg(dst/rel)
            text=bmg_tool.render(msg.msgs[0xA1][0])
            text=text.replace("{2:5:193534}","{2:7:1935b0c034}")
            lines=text.split(r"\n");lines.insert(-1,"Town visits");lines.insert(-1,"Visit town (debug)")
            # Disabled: original other-services menu retained.
            menu=msg.msgs[0xA0][1];extra=msg.msgs[0xA2][1]
            assert len(msg.msgs)<=0xB0
            msg.msgs.extend([[b"",extra] for _ in range(0xB0-len(msg.msgs))])
            day=name=="ypelican_"
            entries=[
                ("Mayor Tortimer is looking for\nresidents with roots here.\nSettle into a roomier home,\nand ask us again!",extra),
                (("Mayor Tortimer has a little\nidea with a rather grand name:\nthe Municipal Visits Program!\nMeet our neighboring towns,\nmake friends and bring back\na story or two! Would you\nlike to be our ambassador?" if day else
                  "The mayor wants an ambassador.\nSomeone to visit other towns\nand make a good impression.\nPreferably while he's napping.\nInterested?")+"{2:4:b2b3}\nI'd love to!\nMaybe later.",menu),
                ("Welcome aboard! I've put your\nname on the mayor's list.\nKeep an eye on your mailbox\nfor news from the program!",extra),
                ("Of course! No rush. Come back\nif the travel bug bites.\nWe'll keep the forms handy!",extra),
                ("You're on our ambassador list!\nTake your invitation to the\ntown gate when you are ready.\nLost the letter? Ask us here!{2:4:baa1}\nCheck invitation\nBack",menu),
            ]
            entries += [
                ("Choose a destination for a\nprogram test visit.",extra),
                ("Ready to go? Return through\nthe gate or press L+R+SELECT\noutdoors. Save after returning\nhome.{2:4:b7a1}\nLet's go!\nNot yet.",menu),
                ("Have a lovely visit!\nBring back a good story!",extra),
                ("Ready to head home?{2:4:b9a1}\nYes, please!\nI'll stay a bit.",menu),
                ("Time to head home.\nSafe travels!",extra),
            ]
            msg.msgs.extend([[bmg_tool.encode(t.replace("\n",r"\n")),a] for t,a in entries])
            msg.msgs.append([bmg_tool.encode("We have checked your post.\nIf an invitation is waiting,\nyou can find it in your mailbox.\nMake room if your box is full!".replace("\n",r"\n")),extra])
            msg.msgs.extend([[b"",extra] for _ in range(0xC0-len(msg.msgs))])
            data=catalog(ROOT/"translations/ambassador_towns.csv")
            names=[struct.unpack_from("<9s",data,8+i*20+8)[0].split(b"\0")[0].decode() for i in range(50)]
            for page in range(25):
                opts=[names[page*2],names[page*2+1],"Next towns","Previous towns","Back"]
                body="Where shall we send you?\nChoose a test destination."
                body+="{2:7:b6b6c0c0a1}\n"+"\n".join(opts)
                msg.msgs.append([bmg_tool.encode(body),menu])
            msg.save(dst/rel);out.append(rel)
    return out
