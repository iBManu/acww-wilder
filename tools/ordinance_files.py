"""Town ordinances: localized civic-counter menus (editable via texts.csv)."""

import struct

from pathlib import Path

import bmg_tool
from features import CROPS_ENABLED
from civic_dialogue import ordinance_intro, paginate

from region_resources import languages



TEXT = {

 'ENG': ('Ordinances', 'Beautiful town', 'Extended hours', 'Back', 'Enable', 'Disable',

  'Town rules, made to suit you! Choose as many as you like.',

  'More rules? Fine. At least these ones are simple.',

  'Flowers will not wilt. Weed growth is reduced by 75%.',

  'Nook and Able Sisters open 7 a.m. to 1 a.m., except during renovations.',

  'This ordinance is inactive.', 'This ordinance is active.',

  'I cannot file this change right now. Please try again after returning to your town.'),

 'SPN': ('Ordenanzas', 'Como una patena', 'Horario ampliado', 'Volver', 'Activar', 'Desactivar',

  'Â¡Unas normas a tu medida! Puedes activar todas las que quieras.',

  'Â¿MÃ¡s normas? Bueno. Al menos estas son sencillas.',

  'Las flores no se marchitan. Crecen un 75% menos de hierbajos.',

  'Manitas y Nook abren de 7:00 a 1:00. Cierran si hay reformas.',

  'Esta ordenanza estÃ¡ inactiva.', 'Esta ordenanza estÃ¡ activa.',

  'Ahora no puedo registrar el cambio. IntÃ©ntalo al volver a tu pueblo.'),

 'FRN': ('ArrÃªtÃ©s', 'Ville fleurie', 'Horaires Ã©tendus', 'Retour', 'Activer', 'DÃ©sactiver',

  'Des rÃ¨gles a ton goÃ»t ! Tu peux en choisir plusieurs.',

  'Encore des rÃ¨gles ? Bon. Celles-ci sont simples.',

  'Les fleurs restent arrosÃ©es et ne fanent pas avec le temps. Seule une vague de mauvaises herbes sur quatre apparait.',

  'Nook et les Soeurs Doigts de FÃ©e ouvrent de 7 h a 1 h. Les travaux restent un jour de fermeture !',

  'Cet arrÃªtÃ© est inactif.', 'Cet arrÃªtÃ© est actif.',

  'Impossible de noter ce choix. RÃ©essaie dans ton village.'),

 'GER': ('Verordnungen', 'Saubere Stadt', 'Lange Ladenzeiten', 'ZurÃ¼ck', 'Aktivieren', 'Deaktivieren',

  'Regeln nach deinem Wunsch! Mehrere sind zugleich mÃ¶glich.',

  'Noch mehr Regeln? Na gut. Diese sind wenigstens einfach.',

  'Blumen bleiben gegossen und verwelken nicht mit der Zeit. Nur jede vierte tÃ¤gliche Unkrautgruppe wÃ¤chst.',

  'Nook und die Schneiderei Ã¶ffnen von 7 bis 1 Uhr. Bei Umbauten bleiben sie geschlossen!',

  'Diese Regel ist inaktiv.', 'Diese Regel ist aktiv.',

  'Das geht gerade nicht. Versuche es in deiner Stadt erneut.'),

 'ITA': ('Ordinanze', 'CittÃ  fiorita', 'Orario esteso', 'Indietro', 'Attiva', 'Disattiva',

  'Regole su misura per te! Puoi sceglierne anche piÃ¹ di una.',

  'Altre regole? Va bene. Almeno queste sono semplici.',

  'I fiori restano annaffiati e non appassiscono col tempo. Cresce solo un gruppo di erbacce su quattro ogni giorno.',

  'Nook e Ago e Filo aprono dalle 7 all una di notte. Restano chiusi durante i lavori!',

  'Questa ordinanza Ã¨ inattiva.', 'Questa ordinanza Ã¨ attiva.',

  'Ora non posso registrarlo. Riprova nel tuo villaggio.'),

}



# Per-character flavour: Pelly is welcoming; Phyllis is terse and mutters.

# Keep mechanical explanations shared so both clerks describe identical rules.

VOICE = {

 'ENG': ("A little care goes a long way!", "More time to find a lovely bargain!", "There we are!", "Well, that's less weeding.", "Longer hours? That's their business.", "Anything else?", "Oh dear!", "Not now."),

 'SPN': ("Â¡Nuestras flores lo agradecerÃ¡n!", "Â¡MÃ¡s tiempo para tus compras!", "Â¡Todo a tu gusto!", "Menos hierbajos, menos trabajo.", "Â¿MÃ¡s horas? AllÃ¡ ellos.", "Â¿Algo mÃ¡s?", "Â¡Vaya, quÃ© contratiempo!", "Ahora no puede ser."),

 'FRN': ("Les fleurs vont etre ravies !", "Plus de temps pour tes emplettes !", "Voila, a ton goÃ»t !", "Moins d'herbes, moins de travail.", "Plus d'heures ? C'est leur affaire.", "Autre chose ?", "Oh, quel dommage !", "Pas maintenant."),

 'GER': ("Das freut unsere Blumen!", "Mehr Zeit zum Einkaufen!", "Ganz nach deinem Wunsch!", "Weniger Unkraut, weniger Arbeit.", "LÃ¤nger offen? Deren Sache.", "Sonst noch was?", "Ach, wie schade!", "Jetzt nicht."),

 'ITA': ("I nostri fiori ringraziano!", "PiÃ¹ tempo per fare acquisti!", "Proprio come piace a te!", "Meno erbacce, meno lavoro.", "PiÃ¹ ore? Affari loro.", "Altro?", "Oh, che peccato!", "Non adesso."),

}



RESET = {

 'ENG': ('Close Reset Center',

  'The Reset Surveillance Center closes. The brothers will maintain tunnels and search for minerals. No more visits for quitting without saving.',

  'A new job for our underground experts!', 'Some peace and quiet. Finally.'),

 'SPN': ('Cerrar C. de Reseteos',

  'El Centro de Reseteos cierra. Los hermanos cuidarÃ¡n tÃºneles y buscarÃ¡n minerales. Ya no vendrÃ¡n a reÃ±irte si sales sin guardar.',

  'Â¡Tenemos otra misiÃ³n para nuestros expertos del subsuelo!', 'Un poco de silencio. Por fin.'),

 'FRN': ('Fermer centre Resetti',

  'Le centre Resetti ferme. Les frÃ¨res entretiendront les tunnels et chercheront des minerais. Plus de visites si tu quittes sans sauvegarder.',

  'Une nouvelle mission pour nos experts du sous-sol !', 'Enfin un peu de calme.'),

 'GER': ('Reset-Center zu',

  'Das Reset-Center schlieÃŸt. Die BrÃ¼der pflegen Tunnel und suchen Mineralien. Kein Besuch mehr, wenn du ohne Speichern aufhÃ¶rst.',

  'Eine neue Aufgabe fÃ¼r unsere Untergrundexperten!', 'Endlich etwas Ruhe.'),

 'ITA': ('Chiudi centro Resetti',

  'Il centro Resetti chiude. I fratelli cureranno i tunnel e cercheranno minerali. Niente visite se esci senza salvare.',

  'Una nuova missione per i nostri esperti del sottosuolo!', 'Finalmente un po di pace.'),

}



CROP = {

 'ENG': ('Year-round crops','Grow crops in any season! They stay alive when the season changes. Disable this rule and out-of-season crops dry up.', 'A little greenhouse spirit for every garden!', 'Even the pumpkins get special treatment.'),

 'SPN': ('Cultivo todo el aÃ±o','Puedes plantar cultivos en cualquier estaciÃ³n. SeguirÃ¡n vivos al cambiar de temporada. Si la desactivas, los de fuera de temporada se secarÃ¡n.', 'Â¡El espÃ­ritu de un invernadero en cada huerto!', 'Hasta las calabazas tienen privilegios.'),

 'FRN': ('Cultures toute annÃ©e','Plante en toute saison ! Les cultures survivent aux changements de saison. Sans cet arrÃªtÃ©, celles hors saison sÃ¨chent.', 'Un esprit de serre dans chaque jardin !', 'MÃªme les citrouilles ont des privilÃ¨ges.'),

 'GER': ('GanzjÃ¤hriger Anbau','Pflanze zu jeder Jahreszeit! Die Pflanzen Ã¼berleben den Jahreszeitenwechsel. Ohne diese Regel vertrocknen Pflanzen auÃŸerhalb ihrer Saison.', 'Ein bisschen GewÃ¤chshaus fÃ¼r jeden Garten!', 'Sogar KÃ¼rbisse bekommen Sonderrechte.'),

 'ITA': ('Colture tutto anno','Coltiva in ogni stagione! Le piante sopravvivono al cambio di stagione. Senza questa regola, quelle fuori stagione seccano.', 'Un po di serra per ogni orto!', 'Perfino le zucche hanno privilegi.'),

}



STAY = {

 'ENG': ('Neighbours stay','Residents will not move away while this rule is active. Anyone already packing will put their boxes away. New neighbours can still fill empty plots.', 'Familiar faces make a town feel like home!', 'No forwarding addresses. Less paperwork.', 'More ordinances'),

 'SPN': ('Vecinos para siempre','Los vecinos no se mudarÃ¡n mientras estÃ© activa. Quienes estÃ©n haciendo las maletas se quedarÃ¡n. PodrÃ¡n llegar vecinos si hay sitio libre.', 'Â¡Da gusto ver las caras de siempre por el pueblo!', 'Sin cambios de domicilio. Menos papeleo.', 'MÃ¡s ordenanzas'),

 'FRN': ('Voisins fidÃ¨les','Les voisins ne dÃ©mÃ©nagent plus. Ceux qui font leurs cartons restent aussi. De nouveaux voisins peuvent occuper les places libres.', 'Quel plaisir de garder nos chers voisins !', 'Moins de changements d adresse. Moins de travail.', 'Autres arrÃªtÃ©s'),

 'GER': ('Nachbarn bleiben','Bewohner ziehen nicht weg. Wer schon packt, bleibt ebenfalls. Neue Nachbarn dÃ¼rfen weiterhin freie PlÃ¤tze beziehen.', 'Vertraute Gesichter machen die Stadt gemÃ¼tlich!', 'Keine neuen Adressen. Weniger Papierkram.', 'Weitere Regeln'),

 'ITA': ('Vicini per sempre','I vicini non traslocano. Anche chi prepara le valigie resterÃ . Nuovi vicini possono ancora occupare i posti liberi.', 'Che bello ritrovare i nostri cari vicini!', 'Niente cambi di indirizzo. Meno scartoffie.', 'Altre ordinanze'),

}



# Confirmation doubles as the next picker, without replaying the introduction.
RECEIPTS = {
    'ENG': (('All set! It is now active.', 'All done! It is now off.'),
            ('Active. Stamp, stamp.', 'Off. One less form.')),
    'SPN': (('Â¡Listo! Ya estÃ¡ activa.', 'Â¡Ya estÃ¡ desactivada!'),
            ('Activada. Otro sello mÃ¡s.', 'Desactivada. Un papel menos.')),
    'FRN': (('VoilÃ , il est en vigueur !', 'VoilÃ , il est abrogÃ© !'),
            ('AdoptÃ©. Encore un tampon.', 'AbrogÃ©. Un dossier de moins.')),
    'GER': (('Prima, sie ist in Kraft!', 'Schon erledigt! Sie ist aus.'),
            ('Aktiv. Noch ein Stempel.', 'Aufgehoben. Weniger Papier.')),
    'ITA': (('Ecco fatto! Ora Ã¨ attiva.', 'Fatto! Ora Ã¨ disattivata.'),
            ('Attivata. Un altro timbro.', 'Disattivata. Un modulo in meno.')),
}


def ordinance_files(src, dst):

    raw = bmg_tool.unwrap((src/'font/fontA_attr.bin').read_bytes())

    widths = {chr(struct.unpack_from('<H',raw,i)[0]):raw[i+2]+1 for i in range(0,len(raw),4)}

    def wrap(text):

        lines=[];line=''

        for word in text.split():

            test=line+(' ' if line else '')+word

            if sum(widths[c] for c in test)>156 and line:

                lines.append(line);line=word

            else:line=test

        if line:lines.append(line)

        return r'\n'.join(lines)

    for lang in languages(src):

        label,beautiful,hours,back,on,off,intro,grump,flowers,times,inactive,active,error=TEXT[lang]

        for who in ('ypelican_','opelican_'):

            rel=Path('script')/lang/'message/sp/npc'/(who+'.bmg')

            msg=bmg_tool.Bmg(dst/rel)

            text=msg.text(0xA1).replace('{2:5:193534}','{2:6:1935da34}')

            opts=text.split(r'\n');opts.insert(-1,label)

            msg.msgs[0xA1][0]=bmg_tool.encode(r'\n'.join(opts))

            menu=msg.msgs[0xA0][1]

            assert len(msg.msgs)<=0xDA

            msg.msgs.extend([[b'',menu] for _ in range(0xDA-len(msg.msgs))])

            day = who == 'ypelican_'

            nice_flowers,nice_hours,nice_status,grump_flowers,grump_hours,grump_status,nice_error,grump_error=VOICE[lang]

            mood='{7:14}' if day else '{7:0}'

            reset_label,reset_body,reset_nice,reset_grump=RESET[lang]

            fourth = STAY[lang][4 if CROPS_ENABLED else 0]
            choices = ('{7:b}{2:7:dbdde0e634}' if CROPS_ENABLED else '{7:b}{2:7:dbdde0e434}')
            choices += r'\n'+r'\n'.join((beautiful,hours,reset_label,fourth,back))
            entries=[ordinance_intro(src,lang,day)+choices]

            for body,flavour in ((flowers,nice_flowers if day else grump_flowers),(times,nice_hours if day else grump_hours)):

                for state,verb in ((inactive,on),(active,off)):

                    if day:

                        lead='{7:14}'+wrap(flavour)+r'\n'+'{7:0}'+wrap(body)

                        status=wrap(state)+r'\n'+'{7:14}'+wrap(nice_status)

                    else:

                        lead='{7:0}'+wrap(body)+r'\n'+'{ff:0:04}'+wrap('('+flavour+')')+'{ff:0:00}'

                        status=wrap(state)+r'\n'+wrap(grump_status)

                    entries.append(lead+r'\n'+status+'{7:b}{2:4:'+('e7' if verb==on else 'e8')+'34}'+r'\n'+verb+r'\n'+back)

            # entries: DA, DB, DC, DD, DE, DF.

            entries.append('{7:0}'+wrap(nice_error if day else grump_error)+r'\n'+wrap(error)+'{7:b}{2:3:34}'+r'\n'+back)

            # E0/E1 are appended so the existing DA..DF IDs stay compatible

            # with the editable translation catalogue.

            for state,verb in ((inactive,on),(active,off)):

                if day:

                    lead='{7:14}'+wrap(reset_nice)+r'\n'+'{7:0}'+wrap(reset_body)

                    status=wrap(state)+r'\n'+'{7:14}'+wrap(nice_status)

                else:

                    lead='{7:0}'+wrap(reset_body)+r'\n'+'{ff:0:04}'+wrap('('+reset_grump+')')+'{ff:0:00}'

                    status=wrap(state)+r'\n'+wrap(grump_status)

                entries.append(lead+r'\n'+status+'{7:b}{2:4:'+('e7' if verb==on else 'e8')+'34}'+r'\n'+verb+r'\n'+back)

            crop_label,crop_body,crop_day,crop_night=CROP[lang]

            for state,verb in ((inactive,on),(active,off)):

                if day:

                    lead='{7:14}'+wrap(crop_day)+r'\n'+'{7:0}'+wrap(crop_body)

                else:

                    lead='{7:0}'+wrap(crop_body)+r'\n'+'{ff:0:04}'+wrap('('+crop_night+')')+'{ff:0:00}'

                entries.append(lead+r'\n'+wrap(state)+'{7:b}{2:4:'+('e7' if verb==on else 'e8')+'34}'+r'\n'+verb+r'\n'+back)

            stay_label,stay_body,stay_day,stay_night,more=STAY[lang]

            for state,verb in ((inactive,on),(active,off)):

                if day:

                    lead='{7:14}'+wrap(stay_day)+r'\n'+'{7:0}'+wrap(stay_body)

                else:

                    lead='{7:0}'+wrap(stay_body)+r'\n'+'{ff:0:04}'+wrap('('+stay_night+')')+'{ff:0:00}'

                entries.append(lead+r'\n'+wrap(state)+'{7:b}{2:4:'+('e7' if verb==on else 'e8')+'34}'+r'\n'+verb+r'\n'+back)

            entries.append(mood+wrap(intro if day else grump)+'{7:b}'+
                ('{2:5:e2e434}'+r'\n'+r'\n'.join((CROP[lang][0],stay_label,back)) if CROPS_ENABLED else
                 '{2:4:e434}'+r'\n'+r'\n'.join((stay_label,back))))

            entries.extend(mood+wrap(text)+choices for text in RECEIPTS[lang][0 if day else 1])
            msg.msgs.extend([[bmg_tool.encode(paginate(src,t)),menu] for t in entries])

            msg.save(dst/rel)

            yield rel

