"""Exercise verified route progression with simulated sensor events only."""
from src.navigation.session import NavigationSession


def rehearse(plan, goal, observations):
    """Observations are (distance_cm, age_s, verified_viewpoint_or_None)."""
    session = NavigationSession(plan, goal)
    if session.state == "READY":
        session.start()
    log = []
    for distance, age, viewpoint in observations:
        speed = session.safety_decision(10, distance, age)
        if session.state == "NAVIGATING" and viewpoint is not None:
            session.confirm_viewpoint(viewpoint, independently_verified=True)
        # A completed segment or localization failure revokes motion request.
        if session.state != "NAVIGATING":
            speed = 0
        log.append((session.state, speed))
        if session.state != "NAVIGATING":
            break
    return session, log
