"""Build Verdina from the owner\'s base ROM; no replacement of Yuka\'s assets."""

from pathlib import Path

import colorsys

import struct

import bmg_tool

from analysis.nitro_tex import lz10,read_tex0

from region_resources import languages

from civic_dialogue import pages



# Each sentence occupies one native three-line page. {1:1} only pauses text.

def seed_pages(src, sentences):

    raw=bmg_tool.unwrap((src/'font/fontA_attr.bin').read_bytes())

    widths={chr(struct.unpack_from('<H',raw,i)[0]):raw[i+2]+1 for i in range(0,len(raw),4)}

    lines=[]

    for sentence in sentences:

        line=''

        for word in sentence.split():

            candidate=line+(' ' if line else '')+word

            if sum(widths[c] for c in candidate)>156 and line:

                lines.append(line);line=word

            else:line=candidate

        lines.append(line)

        while len(lines)%3:lines.append('')

    return '{7:14}'+r'\n'.join(lines)



TEXT={'SPN': (('¡Oh! ¡Un brote nuevo!', 'Ah, no. ¡Eres tú! Soy Verdina.'), ('Comprar semillas', '¿Cultivar verduras?', 'Hasta luego'), ('¡Un huerto! ¡Ya me has alegrado el miércoles!', 'Riega en días distintos y recogerás más. ¡Las plantas también agradecen los mimos!', 'Recoge la cosecha y deja la planta: ¡volverá a darte más!', 'Cada cultivo tiene su estación. ¡Ni yo me pongo a tomar el sol en invierno!'), '¡Aquí van! Yo les hablaría cada mañana. ¡Pero sin despertarlas a gritos!', '¡No cabe ni una hojita más! Haz sitio en los bolsillos y vuelve.', 'Ay, no te llegan las bayas. ¡Yo te guardo las semillas!', 'Hoy no traigo semillas que puedas plantar. ¡El huerto también tiene su calendario!'), 'ENG': (('Oh! A new sprout!', 'Oh, it is you! I am Verdina.'), ('Buy seeds', 'Growing vegetables?', 'See you'), ('A garden! You have made my Wednesday!', 'Water on different days for a bigger harvest. Plants love a little fuss!', 'Pick the harvest and leave the plant. It will keep giving you more!', 'Every crop has its season. Even I would not sunbathe in winter!'), 'Here you go! I would talk to them every morning. Gently, though!', 'Not even a leaf would fit! Make room in your pockets and come back.', 'Oh, you need a few more Bells. I will mind the seeds!', 'No seeds you can plant today. Even a garden has a calendar!'), 'FRN': (('Oh ! Une nouvelle pousse !', "Ah, non ! C'est toi ! Moi, c'est Verdina."), ('Acheter', 'Cultiver des légumes ?', 'Au revoir'), ('Un potager ! Mon mercredi est réussi !', 'Arrose à des jours différents pour récolter plus. Les plants adorent les petits soins !', 'Récolte en laissant le plant : il produira encore !', 'Chaque culture a sa saison. Même moi, je ne bronze pas en hiver !'), 'Voilà ! Parle-leur chaque matin. Tout doucement !', 'Tes poches débordent ! Fais un peu de place.', 'Il te manque des clochettes. Je garde les graines !', "Aucune graine à planter aujourd'hui. Le potager suit les saisons !"), 'GER': (('Oh! Ein neuer Spross!', 'Ach, du bist es! Ich bin Verdina.'), ('Samen kaufen', 'Gemüse anbauen?', 'Bis bald'), ('Ein Beet! Mein Mittwoch ist gerettet!', 'Gieße an verschiedenen Tagen für mehr Ernte. Pflanzen lieben Zuwendung!', 'Ernte und lass die Pflanze stehen. Sie trägt immer wieder!', 'Jede Pflanze hat ihre Saison. Auch ich sonne mich nicht im Winter!'), 'Bitte sehr! Sprich morgens mit ihnen. Aber ganz leise!', 'Deine Taschen sind voll! Schaffe etwas Platz.', 'Es fehlen ein paar Sternis. Ich hüte die Samen!', 'Heute gibt es keine passenden Samen. Auch Beete haben einen Kalender!'), 'ITA': (('Oh! Un nuovo germoglio!', 'Ah, sei tu! Io sono Verdina.'), ('Compra semi', 'Coltivare verdure?', 'A presto'), ('Un orto! Mi hai rallegrato il mercoledì!', 'Annaffia in giorni diversi per raccogliere di più. Le piante adorano le coccole!', 'Raccogli e lascia la pianta: continuerà a produrre!', "Ogni coltura ha la sua stagione. Neanch'io prendo il sole in inverno!"), 'Ecco qui! Parlaci ogni mattina. Ma sottovoce!', 'Hai le tasche piene! Fai un poco di spazio.', 'Ti mancano delle stelline. Custodisco io i semi!', "Oggi non ho semi adatti. Anche l'orto ha un calendario!")}



CATALOG={'SPN': ('¿A quién le buscamos un huerto?', 'Sem. de calabaza', 'Volver'), 'ENG': ('Who needs a little garden?', 'Pumpkin seeds', 'Back'), 'FRN': ('Qui veut un petit potager ?', 'Graines citrouille', 'Retour'), 'GER': ('Wer sucht ein kleines Beet?', 'Kürbissamen', 'Zurück'), 'ITA': ('A chi troviamo un orticello?', 'Semi di zucca', 'Indietro')}



def visitor_lines(src,lang):

    intro,options,tutorial,thanks,full,poor,empty=TEXT[lang]

    menu='{7:b}{2:5:000000}'+r'\n'+r'\n'.join(options)

    prompt,seed,back=CATALOG[lang]

    catalog=seed_pages(src,(prompt,))+'{7:b}{2:4:0000}'+r'\n'+seed+r'\n'+back

    return [seed_pages(src,intro)+menu,catalog,'','']+[seed_pages(src,(t,)) for t in (thanks,full,poor,empty)]+[seed_pages(src,tutorial)+menu]



def seed_visitor_files(src,dst):

    # The held-tool packet lies along the hand axis. Turn a separate copy upright

    # for the field hand-over, preserving the equipped tool's original geometry.

    packet=bytearray((dst/'PItm/Mdl1/50.nsbmd').read_bytes())

    def xyz(word):

        return [((word>>(10*i)&1023)^512)-512 for i in range(3)]

    def pack(v):return sum((c&1023)<<(10*i) for i,c in enumerate(v))

    for off in (0x388,0x47C):

        for at in range(off+8,off+8+12*16,16):

            nx,ny,nz=xyz(struct.unpack_from('<I',packet,at+4)[0])

            x,y,z=xyz(struct.unpack_from('<I',packet,at+12)[0])

            struct.pack_into('<I',packet,at+4,pack((nx,nz,-ny)))

            struct.pack_into('<I',packet,at+12,pack((x,(z-19)*42//30,-y)))

    rel=Path('npc_sp/model/seed_bag.nsbmd');(dst/rel).write_bytes(packet);yield rel

    data=bytearray(lz10((src/'npc/model/80/83.nsbmd').read_bytes()))

    _,palettes,_,_=read_tex0(data)

    changed=0

    for palette in palettes:

        if palette['name']=='cloth':continue

        for n in range(16):

            off=palette['off']+n*2;old=struct.unpack_from('<H',data,off)[0]

            rgb=[(old>>shift&31)/31 for shift in (0,5,10)]

            h,s,v=colorsys.rgb_to_hsv(*rgb)

            if .49<h<.78 and s>.16:

                rgb=colorsys.hsv_to_rgb(.30,s,v)

                color=sum(round(c*31)<<shift for c,shift in zip(rgb,(0,5,10)))

                struct.pack_into('<H',data,off,color);changed+=1

    assert changed>4

    rel=Path('npc_sp/model/verdina.nsbmd');(dst/rel).write_bytes(data);yield rel

    for lang in languages(src):

        rel=Path(f'script/{lang}/2d/2d_menu.bmg')

        menu=bmg_tool.Bmg(dst/rel)

        assert len(menu.msgs)==0xF9

        menu.msgs.append([bmg_tool.encode({'ENG':'Seeds','SPN':'Semillas','FRN':'Graines','GER':'Samen','ITA':'Semi'}[lang]),menu.msgs[0x51][1]])

        # 0xFA belongs to outdoor placement. Keep native 0x29 for its original contexts.
        place={'ENG':'Place furniture','SPN':'Colocar mueble','FRN':'Installer','GER':'Aufstellen','ITA':'Posiziona'}
        menu.msgs.append([bmg_tool.encode(place[lang]),menu.msgs[0x29][1]])
        menu.save(dst/rel);yield rel

        rel=Path(f'script/{lang}/string/st_seed_visitor.bmg')

        name=bmg_tool.Bmg(src/f'script/{lang}/string/st_npc_name.bmg')

        name.msgs=[[bmg_tool.encode('Verdina'),name.msgs[83][1]]]

        name.save(dst/rel);yield rel

        rel=Path(f'script/{lang}/message/sp/etc/sequence2_.bmg')

        msg=bmg_tool.Bmg(dst/rel);attrs=msg.msgs[0xA0][1]

        msg.msgs.extend([[b'',attrs] for _ in range(0xC0-len(msg.msgs))])

        msg.msgs.extend([[bmg_tool.encode(text),attrs] for text in visitor_lines(src,lang)])

        msg.save(dst/rel);yield rel

