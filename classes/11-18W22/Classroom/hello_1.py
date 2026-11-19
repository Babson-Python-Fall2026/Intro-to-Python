
def hello(n):
    if n == 0:
        return
    else:
        print('hello')
        hello(n-1)

    return
hello(5)