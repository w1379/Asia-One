"""Widen the river introduction into the streets of the South Bank still folio.

All positions use the original ward survey, in metres. The North Quay scene
stores the park entrance and market photographs as editable perspective cameras.
"""


def view(take, u):
    if take == 'crossing':
        # Look along the navigation channel, beyond the launch towards the
        # south embankment. Its wake crosses the lower part of the city view.
        return (226-8*u, 141+1.4*u, .9+1.45*u), (53-24*u, 42-10*u, 5.5+6*u), 29
    if take == 'beacon':
        # The boat clears the near left foreground. At the cut the clock lies
        # directly up the keel line, so the eye can travel from wake to dial.
        return (220+2.8*u,141.2+11.85*u,-1.15-.95*u), (28-42*u,35-11*u,4.3+12*u), 29
    if take == 'passage':
        return (215.2+6.5*u,139.8+12.7*u,-1.65-.45*u), (46-72*u,43-29*u,4.1+13.5*u), 25.5
    if take == 'market_street':
        # Folio 12, moving east just outside the open stalls.
        return (-60+6.8*u, -114+.55*u, 1.55), (13+5*u, -101+1.6*u, 7.9-.6*u), 23
    if take == 'skybridge':
        # Folio 10. Stay on Bridgeport Road beneath the actual research link.
        # The 16:9 gate needs a wider lens than the original portrait plate.
        return (41.5+8*u, -117.6+.7*u, 1.58+.38*u), (139+3*u, -115.6, 28+13*u), 20.5
    if take == 'bridge_glass':
        # Inside the clinic/Eastbank link. Its floor is 8.705 m and the
        # real centreline runs from (74,-104.85) to (74.59,-126).
        return (74.48-.16*u, -122+4.5*u, 10.25), (66.2-1.7*u, -100+u, 10.94), 27
    if take == 'bridge_market':
        return (74.2-.06*u,-117.8+3.5*u,10.27), (18,-110+7*u,12.2+u), 32
    if take == 'market_counter':
        # Folio 09. The stalls slide by before the longer sightline through
        # the trading floor opens around the near row of columns.
        return (-25.1+3.7*u, -94.5+.35*u, 1.68), (0+3.2*u, -84-.7*u, 3.12), 29
    if take == 'market_hall':
        return (-31.7+2.3*u,-97.4+.8*u,3.1+.2*u),(2.5+u,-83,3.6),23
    if take == 'market_roof':
        return (-29.5+2.5*u,-97+.6*u,4.4-.25*u),(3,-84.6,3.2),21.5
    if take == 'upper':
        return (34-5*u, -84.5-7*u, 38+9*u), (-27.5-8*u, -156, 72+4*u), 26
    if take == 'skyline':
        # Reverse from the street to the densely built shore. Folio 08's
        # Bridgeport arch supplies a foreground line under the tower crowns.
        return (99-7*u,244+2.7*u,8+1.6*u),(-9-4*u,-40,104+3*u),41
    if take == 'roofs':
        return (120-5*u,-35-2.5*u,58+3*u),(-102,-74+2*u,65+5*u),30
    if take == 'park':
        # Folio 07. End among the arcades and visitors at the park, with the
        # crown of the clock house and the cylinder seen above their roofs.
        return (-166.5+4.5*u, 31.8-1.6*u, 1.88+.28*u), (-41+2*u, -34, 36.5-u), 28
    raise ValueError(take)
