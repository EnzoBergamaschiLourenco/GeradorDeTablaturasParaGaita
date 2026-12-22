from io import BytesIO

import mido


MAX_MIDI_SIZE_BYTES = 25 * 1024 * 1024
MAX_MIDI_TRACKS = 256
MAX_MIDI_EVENTS = 500_000


def validar_conteudo_midi(conteudo: bytes) -> mido.MidiFile:
    """Valida tamanho e estrutura de um arquivo MIDI antes de armazená-lo."""
    if not isinstance(conteudo, bytes) or not conteudo:
        raise ValueError("O arquivo MIDI está vazio ou inválido.")

    if len(conteudo) > MAX_MIDI_SIZE_BYTES:
        raise ValueError("O arquivo MIDI deve ter no máximo 25 MB.")

    try:
        midi = mido.MidiFile(file=BytesIO(conteudo), clip=False)
    except Exception as erro:
        raise ValueError("O conteúdo enviado não é um arquivo MIDI válido.") from erro

    if midi.type not in (0, 1, 2):
        raise ValueError("O tipo do arquivo MIDI não é suportado.")

    if not midi.tracks:
        raise ValueError("O arquivo MIDI não contém trilhas.")

    if len(midi.tracks) > MAX_MIDI_TRACKS:
        raise ValueError(
            f"O arquivo MIDI excede o limite de {MAX_MIDI_TRACKS} trilhas."
        )

    total_eventos = sum(len(track) for track in midi.tracks)

    if total_eventos > MAX_MIDI_EVENTS:
        raise ValueError(
            "O arquivo MIDI excede o limite de eventos permitido."
        )

    return midi
