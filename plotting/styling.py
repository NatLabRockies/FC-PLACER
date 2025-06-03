
def modColor(channel, fraction):
    # darkens a single channel of a color
    # channel: single channel color
    # fraction: modifier to apply (multiplication): [0,1]
    dec = int('0x{}'.format(channel), 16) # convert channel color from hex to decimal form
    modDec = dec * fraction # apply modifier
    modCol = hex(int(modDec)) # convert back to hex -- output is a string of format '0xff'
    # conversion will cull leading 0s, so we need to add those back in
    if len(modCol[2:]) == 2: 
        return modCol[2:]
    else:
        return '0' + modCol[2:]

def darker(color, fraction):
    # darkens the given color to the specified fraction
    # color: rb code of color to darken in format '#rrggbb'
    # fraction: modifier to apply (multiplication): [0,1]
    r = color[1:3] 
    g = color[3:5]
    b = color[5:7]
    return '#{}{}{}'.format(modColor(r, fraction), modColor(g, fraction), modColor(b, fraction))