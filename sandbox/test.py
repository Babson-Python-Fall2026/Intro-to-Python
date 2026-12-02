txt = "a  b"  # Two spaces between a and b

for i in range(len(txt)):
    print(i, len(txt), txt)
    if txt[i] == " ":
        txt = txt[:i] + txt[i + 1:]

print(txt)  # We expect "ab"