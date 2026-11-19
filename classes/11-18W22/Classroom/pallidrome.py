def pallidrome(txt):

    if len(txt) <= 1: return True
    else:
        if txt[0] != txt[-1]: return False
        else:
            txt = txt[1:-1]
            return pallidrome(txt)

print(pallidrome('racecarx'))