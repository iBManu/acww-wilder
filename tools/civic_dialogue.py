"""Short, complete sentences per native three-line dialogue page."""
import re
import struct
import bmg_tool

INTRO = {
 'ENG': (
  ('Here in {4:3}, we are listening to our neighbours!', 'Our residents can suggest changes to town life.', 'Ordinances put those ideas into practice.', 'You can enable several rules, or turn them off again.'),
  ('{4:3} has a programme for residents to suggest town rules.', 'Yes, we actually listen to the suggestions.', 'You can enable several rules, or turn them off again.', '(More forms for me. How lovely.)')),
 'SPN': (
  ('¡En {4:3} queremos escuchar a nuestros vecinos!', 'Podéis proponer cambios para la vida en el pueblo.', 'Las ordenanzas nos ayudan a ponerlos en práctica.', 'Puedes activar varias y desactivarlas cuando quieras.'),
  ('En {4:3} escuchamos las propuestas de los vecinos.', 'Sí, podéis sugerir cambios para el pueblo.', 'Puedes activar varias normas y volver a quitarlas.', '(Más papeleo para mí. Qué alegría.)')),
 'FRN': (
  ('À {4:3}, nous écoutons nos habitants !', 'Chacun peut proposer des changements pour la ville.', 'Les arrêtés donnent vie à ces idées.', 'Tu peux en activer plusieurs et les désactiver ensuite.'),
  ('À {4:3}, les habitants proposent des règles.', 'Oui, nous lisons leurs suggestions.', 'Tu peux activer plusieurs règles et les retirer ensuite.', '(Encore des formulaires. Quelle joie.)')),
 'GER': (
  ('In {4:3} hören wir auf unsere Nachbarn!', 'Alle können Änderungen für die Stadt vorschlagen.', 'Verordnungen setzen diese Ideen um.', 'Du kannst mehrere Regeln ein- und wieder ausschalten.'),
  ('In {4:3} dürfen alle neue Regeln vorschlagen.', 'Ja, wir lesen die Vorschläge sogar.', 'Du kannst mehrere Regeln ein- und wieder ausschalten.', '(Noch mehr Papierkram. Wie schön.)')),
 'ITA': (
  ('A {4:3} ascoltiamo i nostri vicini!', 'Tutti possono proporre cambiamenti per la città.', 'Le ordinanze realizzano queste idee.', 'Puoi attivarne diverse e disattivarle quando vuoi.'),
  ('A {4:3} i vicini possono proporre nuove regole.', 'Sì, leggiamo anche le proposte.', 'Puoi attivare più regole e poi disattivarle.', '(Altri moduli per me. Che gioia.)')),
}

WORKS = {
 'ENG': (
  ('A public works project!', 'What a lovely way to improve our town!', 'You choose the spot.', 'Everyone can donate Bells to the gyroid.', 'We can pay a little at a time!', 'What would you like to build?'),
  ('A public works project? Fine.', 'You pick the spot.', 'Pay the gyroid a bit at a time.', '(At least I am not carrying the bricks.)', 'So, what are we building?')),
 'SPN': (
  ('¡Una obra urbana!', '¡Qué buena idea para mejorar el pueblo!', 'Tú eliges el lugar.', 'Todos podemos dar bayas al giroide.', '¡Podemos pagar poquito a poco!', '¿Qué te gustaría construir?'),
  ('¿Una obra urbana? Vale.', 'Tú eliges el sitio.', 'Puedes pagar a plazos en el giroide.', '(Al menos no cargo los ladrillos.)', 'Bueno, ¿qué vamos a hacer?')),
 'FRN': (
  ('Des travaux publics !', 'Une belle idée pour embellir la ville !', 'Tu choisis le lieu.', 'Le gyroïde recueille les dons.', 'On peut payer petit à petit !', 'Que veux-tu construire ?'),
  ('Des travaux publics ? Bon.', 'Tu choisis le lieu.', 'Paie le gyroïde petit à petit.', '(Je ne porte pas les briques.)', 'Que construit-on ?')),
 'GER': (
  ('Ein Stadtprojekt!', 'So wird unsere Stadt noch schöner!', 'Du suchst den Platz aus.', 'Die Spenden sammelt der Gyroid.', 'Wir können nach und nach zahlen!', 'Was möchtest du bauen?'),
  ('Ein Stadtprojekt? Na gut.', 'Du suchst den Platz aus.', 'Zahle beim Gyroid in Raten.', '(Ich schleppe keine Steine.)', 'Was bauen wir?')),
 'ITA': (
  ('Un progetto pubblico!', 'Una bella idea per migliorare la città!', 'Tu scegli il posto.', 'Il giroide raccoglie le donazioni.', 'Possiamo pagare un poco alla volta!', 'Che cosa vuoi costruire?'),
  ('Un progetto pubblico? Va bene.', 'Tu scegli il posto.', 'Paga il giroide un poco alla volta.', '(Io non porto i mattoni.)', 'Che cosa costruiamo?')),
}

def pages(src, sentences, day):
    raw = bmg_tool.unwrap((src/'font/fontA_attr.bin').read_bytes())
    widths = {chr(struct.unpack_from('<H',raw,i)[0]):raw[i+2]+1 for i in range(0,len(raw),4)}
    def width(text):
        # Town names have eight characters. Reserve the widest native glyphs.
        text = text.replace('{4:3}', 'W'*8)
        return sum(widths[c] for c in re.sub(r'\{[^}]*\}', '', text))
    result=[]
    for sentence in sentences:
        line=''; lines=[]
        for word in sentence.split():
            candidate=line+(' ' if line else '')+word
            if width(candidate)>156 and line:
                lines.append(line); line=word
            else: line=candidate
        lines.append(line)
        assert len(lines)<=3, (sentence,lines)
        body=r'\n'.join(lines)
        if sentence.startswith('('): body='{ff:0:04}'+body+'{ff:0:00}'
        result.append(('{7:14}' if day else '{7:0}')+body)
    return '{1:1}'.join(result)

def ordinance_intro(src, lang, day):
    return pages(src, INTRO[lang][0 if day else 1], day)

def works_intro(src, lang, day):
    return pages(src, WORKS[lang][0 if day else 1], day)+'{7:b}'

def paginate(src, text):
    """Keep choice lists intact; finish body sentences before advancing."""
    raw=bmg_tool.unwrap((src/'font/fontA_attr.bin').read_bytes())
    widths={chr(struct.unpack_from('<H',raw,i)[0]):raw[i+2]+1 for i in range(0,len(raw),4)}
    def width(s):
        s=s.replace('{4:3}','W'*8).replace('{4:f}','40000')
        return sum(widths[c] for c in re.sub(r'\{[^}]*\}','',s))
    body,sep,choices=text.partition('{2:')
    output=[]
    for original in body.split('{1:1}'):
        plain=original.replace(r'\n',' ')
        # A parenthetical aside is one unit, including its closing colour tag.
        # Never put its closing bracket (or half of a sentence) on a new page.
        sentences=[]; start=0
        for end in re.finditer(r'[.!?][)»”"]?(?:\{[^}]*\})*(?:\s+|$)',plain):
            prefix=re.sub(r'\{[^}]*\}','',plain[:end.end()])
            if prefix.count('(')!=prefix.count(')') or re.search(r'\b[ap]\.m\.\s*$',prefix):
                continue
            sentences.append(plain[start:end.end()].strip());start=end.end()
        if plain[start:].strip():sentences.append(plain[start:].strip())
        page=[]
        for sentence in sentences:
            lines=[];line=''
            for word in re.findall(r'(?:\{[^}]*\}|[^\s{])+',sentence):
                candidate=line+(' ' if line else '')+word
                if width(candidate)>156 and line:
                    lines.append(line);line=word
                else:line=candidate
            if line:lines.append(line)
            if len(lines)>3:
                raise ValueError(f'Civic sentence needs editing, not mid-sentence pagination: {sentence}')
            if page and len(page)+len(lines)>3:
                output.append(r'\n'.join(page));page=[]
            page.extend(lines)
        if page:output.append(r'\n'.join(page))
    return '{1:1}'.join(output)+sep+choices
