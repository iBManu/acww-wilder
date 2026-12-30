"""Pumpkin item records and a single textured sprite atlas for the field.

World plants are one transparent quad each, sharing one texture/material.
The original supplied PNGs remain the editable source assets.
"""
from pathlib import Path
import struct
from PIL import Image
import bmg_tool
from region_resources import languages,table_path,item_name_offset
from analysis.nitro_tex import find_tex0,dict_names

SPRITES=Path(__file__).resolve().parent/'crop_sprites'
NAMES={
 'ENG':('pumpkin','pumpkin seeds','pumpkin plant'),
 'SPN':('calabaza','sem. calabaza','planta calabaza'),
 'FRN':('citrouille','graines citrou.','plant citrouille'),
 'GER':('Kürbis','Kürbissamen','Kürbispflanze'),
 'ITA':('zucca','semi di zucca','pianta di zucca'),
}

# Preview products only; their growing plants are not registered yet.
EXTRA_SPRITES=('tomato','carrot','potato','cauliflower','eggplant','strawberry','lombard')
EXTRA_NAMES={
 'ENG':('tomato','carrot','potato','cauliflower','eggplant','strawberry','red cabbage'),
 'SPN':('tomate','zanahoria','patata','coliflor','berenjena','fresa','lombarda'),
 'FRN':('tomate','carotte','pomme de terre','chou-fleur','aubergine','fraise','chou rouge'),
 'GER':('Tomate','Karotte','Kartoffel','Blumenkohl','Aubergine','Erdbeere','Rotkohl'),
 'ITA':('pomodoro','carota','patata','cavolfiore','melanzana','fragola','cavolo rosso'),
}

def inventory_images():
    product=Image.open(SPRITES/'pumpkin_inventory.png').convert('RGBA')
    # Seeds now use the native flower-seed packet; keep the unused atlas cell clear.
    seed=Image.new('RGBA',(16,16))
    plant=Image.open(SPRITES/'pumpking_growing.png').convert('RGBA').resize((16,16),Image.Resampling.NEAREST)
    return (product,seed,plant)+tuple(Image.open(SPRITES/(name+'_inventory.png')).convert('RGBA') for name in EXTRA_SPRITES)

def crop_items(src,dst):
    for lang in languages(src):
        names=NAMES[lang]
        for filename,size in (('always.bin',12),('indoor.bin',4),('dma.bin',20)):
            rel=table_path(src,'item_info',lang,filename)
            data=bytearray((dst/rel).read_bytes());original=(src/rel).read_bytes()
            assert len(data)==0x660*size
            data.extend(bytes((0x6C0-0x660)*size))
            for index in range(0x660,0x6B8):
                seed=index<0x669;extra=index>=0x6B1;product=0x669<=index<0x672 or extra
                donor=0x4FE if seed else 0x518 if product else 0x408
                rec=bytearray(original[donor*size:(donor+1)*size])
                count=1 if extra else index-(0x660 if seed else 0x669)+1 if seed or product else 1
                if filename=='always.bin':struct.pack_into('<H',rec,0,(1400 if product else 0)*count)
                elif filename=='dma.bin':
                    off=item_name_offset(src);name=(EXTRA_NAMES[lang][index-0x6B1] if extra else names[0 if product else 1 if seed else 2]).encode('latin1')
                    assert len(name)<size-off
                    rec[off:]=name.ljust(size-off,b'\0')
                data[index*size:(index+1)*size]=rec
            (dst/rel).write_bytes(data);yield rel

def crop_atlas(src,dst):
    atlas=Image.new('RGBA',(256,64))
    names=['sprout','pumpking_growing','pumpking_bloomed','pumpking_grown_1',
           'pumpking_grown_2','pumpking_grown_3','sprout_dead']
    for n,name in enumerate(names):atlas.alpha_composite(Image.open(SPRITES/(name+'.png')).convert('RGBA').crop((0,8,32,32)),(n*32,0))
    for n,image in enumerate(inventory_images()):
        xy=(224+(n%2)*16,(n//2)*16) if n<3 else ((n-3)*16,32)
        atlas.alpha_composite(image,xy)
    q=atlas.convert('RGB').quantize(colors=15);pal=q.getpalette()
    pixels=[0 if a<128 else q.getpixel((x,y))+1 for y in range(64) for x in range(256) for a in [atlas.getpixel((x,y))[3]]]
    texels=bytes(pixels[i]|pixels[i+1]<<4 for i in range(0,len(pixels),2))
    palette=struct.pack('<16H',0,*[sum((pal[n*3+c]>>3)<<(5*c) for c in range(3)) for n in range(15)])
    donor=(dst/'fg/glowing.nsbmd').read_bytes();tx=find_tex0(donor)
    u16=lambda d,a:struct.unpack_from('<H',d,a)[0]
    u32=lambda d,a:struct.unpack_from('<I',d,a)[0]
    tex=bytearray(donor[tx:tx+u32(donor,tx+4)])
    end=max(u16(tex,14)+u16(tex,u16(tex,14)+2),u32(tex,52)+u16(tex,u32(tex,52)+2))
    header=tex[:end];header.extend(bytes(-len(header)%8));data_at=len(header)
    # Every donor texture/palette name resolves to the same small atlas.
    # Keeping the native dictionaries preserves Nitro's name-binding tree.
    for _,off in dict_names(header,u16(header,14)):
        struct.pack_into('<I',header,off,(5<<20)|(3<<23)|(3<<26)|(1<<29))
        struct.pack_into('<I',header,off+4,0)
    for _,off in dict_names(header,u32(header,52)):struct.pack_into('<HH',header,off,0,0)
    struct.pack_into('<H',header,12,len(texels)//8);struct.pack_into('<I',header,20,data_at)
    struct.pack_into('<H',header,28,0);struct.pack_into('<II',header,36,data_at+len(texels),data_at+len(texels))
    struct.pack_into('<H',header,48,len(palette)//8);struct.pack_into('<I',header,56,data_at+len(texels))
    tex=header+texels+palette;struct.pack_into('<I',tex,4,len(tex))
    mdl_at=u32(donor,16);mdl=bytearray(donor[mdl_at:mdl_at+u32(donor,mdl_at+4)])
    model=u32(mdl,u16(mdl,14)+12)
    # Replace the single shape's display list at runtime for each atlas cell.
    header=bytearray(donor[:16]);struct.pack_into('<IHH',header,8,24+len(mdl)+len(tex),16,2)
    path=Path('fg/crops.nsbmd');(dst/path).write_bytes(header+struct.pack('<II',24,24+len(mdl))+mdl+tex)
    yield path

def inventory_icon_blobs(vanilla):
    pal=struct.unpack('<128H',(vanilla/'menu/icon/b_obj_itm.bpl').read_bytes())
    rgb=lambda v:tuple(((v>>k)&31)*255//31 for k in (0,5,10))
    colors=[[rgb(v) for v in pal[k*16:(k+1)*16]] for k in range(8)]
    sprites=[];banks=[];digits=[]
    for im in inventory_images():
        opaque=[c[:3] for c in im.getdata() if c[3]>=128]
        error=lambda bank:sum(min(sum((a-b)**2 for a,b in zip(c,v)) for v in colors[bank][1:]) for c in opaque)
        bank=min(range(8),key=error);banks.append(bank+7)
        nearest=lambda c: min(range(1,16),key=lambda i:sum((a-b)**2 for a,b in zip(c,colors[bank][i])))
        digits.append(nearest((255,255,255))<<4|nearest((49,41,32)))
        pixels=[0 if im.getpixel((x,y))[3]<128 else nearest(im.getpixel((x,y))[:3]) for y in range(16) for x in range(16)]
        sprites.append([pixels[i]|pixels[i+1]<<4 for i in range(0,256,2)])
    # Icons are read into a temporary stack buffer, never a permanent arena.
    return [bytes(sprite)+bytes((bank,digit)) for sprite,bank,digit in zip(sprites,banks,digits)]

def crop_inventory_icons(src,dst):
    blobs=inventory_icon_blobs(src)
    for i,blob in enumerate(blobs):
        rel=Path(f'menu/crop/{i:02d}.bin');(dst/rel).parent.mkdir(parents=True,exist_ok=True)
        (dst/rel).write_bytes(blob);yield rel

SHOP={
 'ENG':('Crop seeds','Pumpkin seeds','Yes, yes! A little trial\nfor our budding farmers!\nThese seeds are free, hm?','How many would you like?','More','Back',
        'There you are! Plant them\nin autumn. Water them on\ndifferent days for more\npumpkins, yes? A little\ncare can be quite fruitful!','Oh dear! Your pockets are\nfull. Make a little room\nand we can try again, hm?'),
 'SPN':('Semillas de cultivo','Sem. de calabaza','¡Sí, sí! Una prueba para\nnuestros futuros granjeros.\n¡Estas semillas son gratis!','¿Cuántas te preparo?','Más','Volver',
        '¡Aquí tienes! Plántalas\nen otoño. Si las riegas en\ndías distintos, darán más\ncalabazas. ¡El esfuerzo\ntambién da sus frutos, sí!','¡Vaya! No te caben en\nlos bolsillos. Haz un poco\nde sitio y volvemos a\nintentarlo, ¿sí?'),
 'FRN':('Graines de culture','Graines citrouille','Oui, oui ! Un essai pour\nnos futurs fermiers !\nCes graines sont gratuites.','Combien en veux-tu ?','Suite','Retour',
        'Et voila ! Plante-les en\nautomne. Arrose plusieurs\njours pour récolter plus\nde citrouilles, oui !','Oh ! Tes poches sont\npleines. Fais de la place\net reviens me voir !'),
 'GER':('Anbausamen','Kürbissamen','Ja, ja! Ein Versuch für\nunsere neuen Gärtner!\nDiese Samen sind gratis.','Wie viele möchtest du?','Mehr','Zurück',
        'Bitte sehr! Pflanze sie\nim Herbst. Gieße an\nmehreren Tagen für mehr\nKürbisse. Das lohnt sich!','Oh! Deine Taschen sind\nvoll. Schaffe Platz, dann\nversuchen wir es erneut.'),
 'ITA':('Semi da coltivare','Semi di zucca','Sì, sì! Una prova per i\nnostri futuri contadini!\nQuesti semi sono gratis.','Quanti ne vuoi?','Altri','Indietro',
        'Ecco qui! Piantali in\nautunno. Annaffia in\ngiorni diversi per avere\npiù zucche, sì!','Oh! Le tasche sono piene.\nFai un po di spazio e\nriproviamo, sì?'),
}

def crop_shop_text(src,dst):
    import re
    for lang in languages(src):
        rel=Path(f'script/{lang}/message/sp/npc/raccoon_.bmg')
        msg=bmg_tool.Bmg(dst/rel if (dst/rel).exists() else src/rel)
        label,seed,intro,quantity,more,back,thanks,full=SHOP[lang]
        attrs=msg.msgs[6][1]
        # Free seed pages remain for development, but Verdina owns the public shop.
        assert len(msg.msgs)<=0x60
        msg.msgs.extend([[b'',attrs] for _ in range(0x60-len(msg.msgs))])
        lines=['{7:14}'+intro.replace('\n',r'\n')+'{7:b}{2:4:6106}'+r'\n'+seed+r'\n'+back]
        for page in range(3):
            options=[str(page*3+n) for n in (1,2,3)]
            dest='000000'+(f'{0x62+page:02x}60' if page<2 else '60')
            if page<2:options.append(more)
            options.append(back)
            lines.append('{7:b}'+quantity+'{2:'+str(len(options)+2)+':'+dest+'}'+r'\n'+r'\n'.join(options))
        lines.extend(['{7:14}'+thanks.replace('\n',r'\n')+'{7:b}{2:3:06}'+r'\n'+back,
                      '{7:0}'+full.replace('\n',r'\n')+'{7:b}{2:3:61}'+r'\n'+back])
        msg.msgs.extend([[bmg_tool.encode(text),attrs] for text in lines]);msg.save(dst/rel)
        yield rel


def crop_seed_tool(src,dst):
    """Rigid held seed packet: retain the stock tool skeleton/material binding.

    Generated from the owner's base model at build time; no Nintendo model
    binary is stored in the repository. Model 50 has no vanilla asset.
    """
    data=bytearray(bmg_tool.unwrap((src/'PItm/Mdl0/16.nsbmd').read_bytes()))
    assert len(data)==3604 and data[:4]==b'BMD0'
    vertices=[(-12,-3,4),(12,-3,4),(12,3,4),(-12,3,4),
              (-12,-3,34),(12,-3,34),(12,3,34),(-12,3,34)]
    faces=[(0,1,5,4),(0,4,7,3),(1,2,6,5),(3,7,6,2),(4,5,6,7),(0,3,2,1)]
    normals=[(0,-511,0),(-511,0,0),(511,0,0),(0,511,0),(0,0,511),(0,0,-511)]
    xyz=lambda p:sum((a&1023)<<(10*i) for i,a in enumerate(p))
    for off,words,first in ((0x388,61,0),(0x47C,96,3)):
        dl=[0x40,1]
        for face in range(first,first+3):
            for i,v in enumerate(faces[face]):
                u=240 if i in (1,2) else 0;vtex=496 if i>=2 else 0
                dl.extend((0x242221,xyz(normals[face]),u|(vtex<<16),xyz(vertices[v])))
        dl.append(0x41);dl.extend([0]*(words-len(dl)))
        struct.pack_into('<'+str(words)+'I',data,off,*dl)
    # The shovel's shaft must not appear underneath the packet.
    struct.pack_into('<I',data,0x374,0);struct.pack_into('<I',data,0x384,0)
    palette=[0,0x2D6B,0x6F7B,0x7FFF,0x2651,0x19A9,0x0D04,0x03FF,
             0x025F,0x0117,0x14A5,0x4210,0x56B5,0x6318,0x739C,0x7FFF]
    struct.pack_into('<16H',data,0xDF4,*palette)
    def pixel(x,y):
        if x in (0,15) or y in (0,31):return 1
        if y<5 or y>27:return 4
        if y==5 or y==27:return 5
        if 10<=y<=23 and 3<=x<=12:
            if (x-7)**2*2+(y-17)**2<40:return 8 if x%3 else 9
        if 7<=y<=10 and 7<=x<=8:return 6
        return 2
    tex=bytes(pixel(x,y)|(pixel(x+1,y)<<4) for y in range(32) for x in range(0,16,2))
    data[0xBD4:0xCD4]=tex;data[0xCD4:0xDD4]=tex
    rel=Path('PItm/Mdl1/50.nsbmd');(dst/rel).parent.mkdir(parents=True,exist_ok=True)
    (dst/rel).write_bytes(data);yield rel
