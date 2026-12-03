from .render import render_event

for _event in ("train_events/event_002", "train_events/event_013"):
    print(render_event(_event))