
from clear_screen import clear
from pause import pause
from load_data import load_data

from menu_print import menu_print

clear()

def pems():    

    while True:
        clear()        

        MENUS = load_data() 

        '''
        Instead of hard-coding the starting menu, let's establish a convention:
        the first key in the menus dictionary identifies the starting menu.
         '''

        menu_names = list(MENUS.keys())
        stack = [menu_names[0]]        

        while stack:

            print(stack)

            cur_menu = MENUS[stack[-1]]
            menu_print(cur_menu)

            if len(stack) == 1:
                txt = "Choice (Enter to exit): "
            else:
                txt = "Choice (Enter to go back): "

            while True:
                choice = input(txt).strip()
                if choice == '':
                    break
                try:
                    choice = int(choice)
                    if 1 <= choice <= len(cur_menu['options']):
                        break
                    else:
                        raise ValueError
                except ValueError:
                    txt = 'Enter a valid choice: '

            if choice == "":
                stack.pop()
                continue

            option = cur_menu["options"][choice - 1]

            if option.get("action") is not None:
                if option["action"]() is False:
                    continue

            if option["next_menu"] is not None:
                stack.append(option["next_menu"])

        print("Logged off.")
        pause(2)
        break


if __name__ == "__main__":
    pems()
