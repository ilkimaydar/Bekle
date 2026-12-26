"""Invented notes of an invented person, to play with."""
from __future__ import annotations


def example() -> tuple[str, list[tuple[str, str]]]:
    """a question that needs the notes of two days, and twenty notes, each a pair (day, text), the oldest first"""
    notes = [("2026-04-18", "The new bicycle has arrived. It is blue, 24 gears, and I still have to find a good lock for it."),
             ("2026-04-19", "Mira called. She moves to Porto in June and wants help with the boxes."),
             ("2026-04-22", "Dentist on the 6th of May at 9:30, bring the old X-ray."),
             ("2026-04-25", "Planted four tomatoes and a row of beans on the balcony."),
             ("2026-04-27", "The lock is ordered, 38 euros, comes on Thursday."),
             ("2026-05-02", "First bicycle ride to the lake, 18 kilometres. The left brake squeaks."),
             ("2026-05-03", "Brake repaired at the shop near the station, 12 euros. They say it was only dirt."),
             ("2026-05-04", "Read the first half of the book on glaciers, slow but good."),
             ("2026-05-06", "Dentist: nothing to do, next visit in November."),
             ("2026-05-08", "Mira found a flat with two rooms. The keys come on the 12th of June."),
             ("2026-05-09", "Rode to the lake again, the long way round this time, 27 kilometres, with a stop at the mill."),
             ("2026-05-10", "Legs are tired. Pancakes for lunch, the recipe of my aunt: three eggs, not two."),
             ("2026-05-13", "The boiler makes a noise. The landlord sends somebody on Friday."),
             ("2026-05-15", "The boiler is fine again, it was a valve. The man was here for ten minutes."),
             ("2026-05-17", "Rain all day. Finished the book on glaciers."),
             ("2026-05-20", "Two of the four tomatoes have flowers."),
             ("2026-05-23", "Lunch with Tomas. He sells his kayak for 250 euros, I said I would think about it."),
             ("2026-05-27", "No kayak: there is no place for it in the cellar."),
             ("2026-05-30", "Bought a map of the coast for the trip with Mira in July."),
             ("2026-06-02", "The beans are higher than the railing now.")]
    return "How many kilometres did I ride to the lake in May altogether?", notes
