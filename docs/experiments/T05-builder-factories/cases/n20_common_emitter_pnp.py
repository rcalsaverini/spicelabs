from dimensional import Ohm, kOhm, uF

from t05_dsl import FilmCapacitorSpec, PNPTransistorSpec, ResistorSpec, common_emitter


def rejected() -> None:
    common_emitter(PNPTransistorSpec(part="BC557A"), ResistorSpec(47 * kOhm), ResistorSpec(10 * kOhm), ResistorSpec(4_700 * Ohm), ResistorSpec(1_000 * Ohm), FilmCapacitorSpec(1 * uF), FilmCapacitorSpec(1 * uF))  # expect-error
