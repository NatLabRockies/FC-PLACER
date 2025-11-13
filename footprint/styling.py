"""
File: styling.py
Author: Andy Berres
Date: May 2025
Description: Some functions that help with styling (similar colors but darker).
Note: Not currently in use
"""


def darkerChannel(channel, multiplier):
    """
    Take a single color channel and make it darker using a multiplier.

    Args:
        'cc' (2 digit hex): single channel of color, in 2-digit hex (no #)
        multiplier (float): multiplier (should be [0,1])

    Returns:
        'cc' (2 digit hex): updated channel of color, in 2-digit hex (no #)
    """

    # darkens a single channel of a color
    # channel: single channel color
    # fraction: modifier to apply (multiplication): [0,1]
    dec = int('0x{}'.format(channel), 16) # convert channel color from hex to decimal form
    modDec = dec * multiplier # apply modifier
    modCol = hex(int(modDec)) # convert back to hex -- output is a string of format '0xff'
    # conversion will cull leading 0s, so we need to add those back in
    if len(modCol[2:]) == 2: 
        return modCol[2:]
    else:
        return '0' + modCol[2:]


def darker(color, multiplier):
    """
    Take a color and make it darker using a multiplier.

    Args:
        color (6 digit hex): hex code for color (with #)
        multiplier (float): multiplier (should be [0,1])

    Returns:
        color (6 digit hex): darker color (with #)
    """

    # darkens the given color to the specified fraction
    # color: rb code of color to darken in format '#rrggbb'
    # fraction: modifier to apply (multiplication): [0,1]
    r = color[1:3] 
    g = color[3:5]
    b = color[5:7]
    return '#{}{}{}'.format(darkerChannel(r, multiplier), darkerChannel(g, multiplier), darkerChannel(b, multiplier))