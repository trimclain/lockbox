import argparse
import logging
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog

from cryptography.fernet import InvalidToken

from . import rpg
from .paths import vault_path
from .vault import Vault

logger = logging.getLogger("lockbox")

# ********************************* GLOBALS ***********************************
ICON_PATH = Path(__file__).with_name("icon3.png")

# Customizing root
main_font = ("Arial", 14)  # 10 fonts
button_font = ("Arial", 14)  # font of 3 Buttons on main window
listbox_item_font = ("Arial", 14)  # font of listbox items

MAIN_COLOR = "#ACC0D5"  # status, infolabel and  midframe color

DEL_BTN_COLOR = "#800000"
SHOW_BTN_COLOR = "#364B61"
ADD_BTN_COLOR = "#F5F5F5"
GENERATE_BTN_COLOR = "#56A656"
HIGHLIGHT_COLOR = "#A1B0BC"

# ********************************* CLASSES ***********************************
class PopupWindow:

    attempts = 0

    def __init__(self, master):
        top = self.top = tk.Toplevel(master)
        top.title("")
        top.resizable(width=False, height=False)
        icon1 = tk.PhotoImage(file=ICON_PATH)
        top.tk.call("wm", "iconphoto", top._w, icon1)
        top.focus_force()
        self.popup_window_label = tk.Label(
            top, text=" Password: ",
            font=("Bitstream Vera Serif", 15),
            justify=tk.CENTER
        )
        self.popup_window_label.pack(pady=3)
        self.popup_window_entry = tk.Entry(top, show="*", width=25, bd=3)
        self.popup_window_entry.pack(pady=7)
        self.popup_window_entry.bind("<Return>", self.cleanup)
        self.b = tk.Button(
            top, text="Submit", command=self.cleanup, font=main_font, bd=2
        )
        self.b.pack(pady=3)
        self.popup_window_entry.focus()
        # do after close button pressed
        top.protocol("WM_DELETE_WINDOW", self.on_closing)

    def cleanup(self, event=None):
        password = self.popup_window_entry.get()
        if not password:
            return

        self.popup_window_entry.delete(0, tk.END)
        try:
            vault.unlock(password)
        except InvalidToken:
            self.attempts += 1
            logger.warning("Vault unlock rejected. Attempt %d of 3", self.attempts)
            messagebox.showerror(
                "Unlock failed",
                f"Wrong password or damaged vault. Remaining attempts: {3 - self.attempts}",
                parent=self.top,
            )
            if self.attempts == 3:
                self.on_closing()
            else:
                self.popup_window_entry.focus_set()
            return
        except (OSError, ValueError) as error:
            logger.error("Could not open vault (%s)", type(error).__name__)
            messagebox.showerror("Could not open vault", str(error), parent=self.top)
            self.on_closing()
            return

        logger.info("Vault unlocked")
        self.top.destroy()
        update_listbox()
        root.deiconify()

    def on_closing(self):
        self.top.destroy()
        root.destroy()


class AccountWindow:

    def __init__(self, master, name=None):
        self.name = name
        editing = name is not None
        title = "Edit Account" if editing else "New Account"
        root.withdraw()
        window = self.window = tk.Toplevel(master)
        window.title(title)
        window.resizable(width=False, height=False)
        icon2 = tk.PhotoImage(file=ICON_PATH)
        window.tk.call("wm", "iconphoto", window._w, icon2)
        window.focus_force()

        self.head_label = tk.Label(
            window, text=title, font=("Bitstream Vera Serif", 18))
        self.accname_label = tk.Label(window, text="Name: ", font=main_font)
        self.login_label = tk.Label(window, text="Login: ", font=main_font)
        self.passw_label = tk.Label(window, text="Password: ", font=main_font)
        self.accname = tk.Entry(window, font=main_font, bd=2, width=30)
        self.login = tk.Entry(window, font=main_font, bd=2, width=30)
        self.password = tk.Entry(window, font=main_font, bd=2, width=30)
        if editing:
            login, _, password = vault.accounts[name].partition("\nPassword: ")
            self.accname.insert(0, name)
            self.accname.config(state="readonly")
            self.login.insert(0, login.removeprefix("Login: "))
            self.password.insert(0, password)
        self.password.bind("<Return>", self.submit)
        button_row = tk.Frame(window)
        self.generate_b = tk.Button(button_row, text="Generate", command=self.generate_command,
                                    font=main_font, bg=GENERATE_BTN_COLOR, bd=3, padx=10, pady=8)
        self.generate_b.config(highlightbackground=HIGHLIGHT_COLOR)
        self.submit_b = tk.Button(button_row, text="Save" if editing else "Add", command=self.submit,
                                  font=main_font, bg="white", bd=3, padx=40, pady=8)
        self.submit_b.config(highlightbackground=HIGHLIGHT_COLOR)

        self.head_label.grid(columnspan=2, row=0)
        self.accname_label.grid(row=1, sticky=tk.E, padx=5)
        self.login_label.grid(row=2, sticky=tk.E, padx=5)
        self.passw_label.grid(row=3, sticky=tk.E, padx=5)

        self.accname.grid(row=1, column=1, padx=5, pady=2)
        self.login.grid(row=2, column=1, padx=5, pady=2)
        self.password.grid(row=3, column=1, padx=5, pady=2)

        button_row.grid(row=4, column=1, sticky=tk.EW, padx=5, pady=4)
        button_row.columnconfigure(0, weight=1)
        self.generate_b.grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.submit_b.grid(row=0, column=1, sticky=tk.E)

        (self.login if editing else self.accname).focus()

        # do after close button pressed
        window.protocol("WM_DELETE_WINDOW", self.on_closing)

    def submit(self, event=None):
        name = self.accname.get()
        log = self.login.get()
        pas = self.password.get()
        if name and log and pas:
            accounts = dict(vault.accounts)
            accounts[name] = f"Login: {log}\nPassword: {pas}"
            operation = "edit account" if self.name is not None else "add account"
            if not save_accounts(accounts, self.window, operation):
                return
            if self.name is not None:
                self.on_closing()
                listbox.selection_set(sorted(vault.accounts).index(name))
                update_status()
                return
            self.accname.delete(0, "end")
            self.login.delete(0, tk.END)
            self.password.delete(0, "end")
            messagebox.showinfo(
                "Success", "{} was successfuly added!".format(name))
            self.window.focus_force()
            self.accname.focus()

    def generate_command(self):
        newpw = rpg.generate_password()
        self.password.delete(0, "end")
        self.password.insert(0, newpw)

    def on_closing(self):
        self.window.destroy()
        root.deiconify()
        update_listbox()
        status_bar.config(text="")


class NameOrPasChangeWindow:

    def __init__(self, master, oldname=""):
        root.withdraw()
        if oldname:
            self.oldname = oldname
        popWin = self.popWin = tk.Toplevel(root)
        if oldname:
            popWin.title("Rename")
        else:
            popWin.title("New Password")
        popWin.resizable(width=False, height=False)
        icon3 = tk.PhotoImage(file=ICON_PATH)  # Icon
        popWin.tk.call("wm", "iconphoto", popWin._w, icon3)
        popWin.focus_force()
        if oldname:
            what = "Account Name"
        else:
            what = "Password"

        self.h_label = tk.Label(
            popWin, text=f"Enter new {what}", font=main_font)
        self.h_label.pack()
        self.en_box = tk.Entry(popWin, width=25, bd=3, font=main_font)
        if oldname:
            self.en_box.insert(0, oldname)
        self.en_box.pack(padx=5)
        # binding Enter to same Button function
        action = self.adname if oldname else self.changepass
        self.en_box.bind("<Return>", action)
        self.en_box.focus()
        self.btn = tk.Button(popWin, text="Submit", font=main_font, bd=2)
        self.btn.config(command=action)
        if not oldname:
            self.en_box.config(show="*")
        self.btn.pack(side="right")

        # do after close button pressed
        popWin.protocol("WM_DELETE_WINDOW", self.on_closing)

    def adname(self, event=None):
        enteredname = self.en_box.get()
        if enteredname:
            self.en_box.delete(0, "end")
            accounts = dict(vault.accounts)
            accounts[enteredname] = accounts.pop(self.oldname)
            if not save_accounts(accounts, self.popWin, "rename account"):
                return
            ok = messagebox.showinfo(
                "Success", f"{self.oldname} was successfuly changed to {enteredname}")
            if ok == "ok":
                self.on_closing()

    def changepass(self, event=None):
        enteredpass = self.en_box.get()
        if enteredpass:
            self.en_box.delete(0, "end")
            if not confirm_password(enteredpass, self.popWin):
                return
            try:
                vault.change_password(enteredpass)
            except (OSError, ValueError) as error:
                logger.error("Could not update vault password (%s)", type(error).__name__)
                messagebox.showerror("Could not update password", str(error), parent=self.popWin)
                return
            logger.info("Vault password updated")
            ok = messagebox.showinfo("Success", "Password updated successfuly")
            if ok == "ok":
                self.on_closing()

    def on_closing(self):
        self.popWin.destroy()
        root.deiconify()
        update_listbox()
        status_bar.config(text="")


# ******************************** FUNCTIONS **********************************
def confirm_password(password, parent):
    confirmation = simpledialog.askstring(
        "Confirm password", "Re-enter the new vault password:", show="*", parent=parent
    )
    if confirmation is None:
        return False
    if confirmation != password:
        messagebox.showerror("Password mismatch", "The passwords do not match.", parent=parent)
        return False
    return True


def save_accounts(accounts, parent, operation):
    try:
        vault.save(accounts)
    except OSError as error:
        logger.error("Could not %s (%s, errno=%s)", operation, type(error).__name__, error.errno)
        messagebox.showerror("Could not save accounts", str(error), parent=parent)
        return False
    logger.info("Account change saved (%s)", operation)
    return True


def update_listbox():
    listbox.delete(0, "end")
    for name in sorted(vault.accounts):
        listbox.insert(tk.END, name)
    account_action_state = tk.NORMAL if vault.accounts else tk.DISABLED
    del_button.config(state=account_action_state)
    show_button.config(state=account_action_state)
    info_label.config(text="")


def update_status(event=None):
    tup = listbox.curselection()
    if tup:
        len_accs = len(vault.accounts)
        texnum = tup[0] + 1
        status_bar.config(text=f"{texnum} of {len_accs}")
        info_label.config(text="")


def show_info():
    tup = listbox.curselection()
    if tup:
        accname = listbox.get(tup[0])
        info_label["text"] = vault.accounts[accname]


def delete_acc():
    tup = listbox.curselection()
    if tup:
        answer = messagebox.askquestion(
            "Delete", "Are you sure you want to delete this account?")
        if answer == "yes":
            accounts = dict(vault.accounts)
            del accounts[listbox.get(tup[0])]
            if save_accounts(accounts, root, "delete account"):
                update_listbox()
                status_bar.config(text="")

def rename_entry():
    tup = listbox.curselection()
    if tup:
        currentselection = tup[0]
        oldname = listbox.get(currentselection)
        NameOrPasChangeWindow(root, oldname=oldname)
    else:
        messagebox.showinfo("Choose Item", "You need to select an Account.")


def edit_entry():
    selection = listbox.curselection()
    if selection:
        AccountWindow(root, name=listbox.get(selection[0]))
    else:
        messagebox.showinfo("Choose Item", "You need to select an Account.")


def change_main_pass():
    NameOrPasChangeWindow(root)


def report_callback_exception(exc_type, _error, _traceback):
    # Tk error messages can include values passed to widgets.
    logger.error("Unexpected error in UI callback (%s)", exc_type.__name__)


def open_vault():
    if vault.path.exists():
        PopupWindow(root)
        return True

    while True:
        password = simpledialog.askstring(
            "Create vault", "Choose a new vault password:", show="*", parent=root
        )
        if password is None:
            return False
        if not password:
            messagebox.showerror("Password required", "Enter a non-empty password.", parent=root)
            continue
        if confirm_password(password, root):
            break

    try:
        vault.change_password(password)
    except (OSError, ValueError) as error:
        logger.error("Could not create vault (%s)", type(error).__name__)
        messagebox.showerror("Could not create vault", str(error), parent=root)
        return False

    logger.info("Vault created")
    update_listbox()
    root.deiconify()
    return True


def main():
    global vault, root, listbox, del_button, show_button, info_label, status_bar

    parser = argparse.ArgumentParser(description="Run the Lockbox password manager.")
    parser.add_argument("--verbose", "-v", action="store_true", help="Log successful operations too.")
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    path = vault_path()
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    except OSError as error:
        parser.exit(1, f"Could not create the vault directory: {error}\n")
    vault = Vault(path)

    root = tk.Tk()
    root.report_callback_exception = report_callback_exception
    logger.info("Lockbox started")
    root.title("Password Manager")  # Title
    icon = tk.PhotoImage(file=ICON_PATH)  # Icon
    root.tk.call("wm", "iconphoto", root._w, icon)
    root.withdraw()


    # ------------------
    # Menu Bar

    menubar = tk.Menu(root)
    root.config(menu=menubar)

    # File item
    file_menu = tk.Menu(menubar)
    menubar.add_cascade(label="File", menu=file_menu)
    file_menu.add_command(label="Rename", command=rename_entry)
    file_menu.add_command(label="Edit", command=edit_entry)
    file_menu.add_separator()
    file_menu.add_command(label="Exit", command=root.quit)

    # Option item
    option_menu = tk.Menu(menubar)
    menubar.add_cascade(label="Options", menu=option_menu, state="disabled")
    # changes whole status, infolabel and midframe colors
    option_menu.add_command(label="Change Font")
    option_menu.add_command(label="Change Background Color")
    option_menu.add_command(label="Change Add Account Button Color")
    option_menu.add_command(label="Change Show Button Color")
    option_menu.add_command(label="Change Delete Button Color")


    # Change Password item
    change_pass_menu = tk.Menu(menubar)
    menubar.add_cascade(label="Password", menu=change_pass_menu)
    change_pass_menu.add_command(label="EDIT", command=change_main_pass)


    # ------------------
    # Frames
    top_frame = tk.LabelFrame(root)
    mid_frame = tk.LabelFrame(root, bg=MAIN_COLOR)
    bot_frame = tk.LabelFrame(root)

    # Top Frame
    scrollbar = tk.Scrollbar(top_frame)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    listbox = tk.Listbox(top_frame, width=40, height=15,
                         font=listbox_item_font, yscrollcommand=scrollbar.set)
    # listbox.config(selectmode=tk.SINGLE) for single choice in lisstbox
    listbox.bind("<<ListboxSelect>>", update_status)
    listbox.pack(fill=tk.BOTH, expand=True)
    scrollbar.config(command=listbox.yview)

    # Middle Frame
    del_button = tk.Button(mid_frame, text="Delete", font=button_font,
                           bg=DEL_BTN_COLOR, fg="white", bd=3, command=delete_acc)
    del_button.pack(side="left", ipadx=15, ipady=7, padx=(1, 4))
    show_button = tk.Button(mid_frame, text="Show", font=button_font,
                            bd=3, bg=SHOW_BTN_COLOR, fg="white", command=show_info)
    show_button.pack(side="left", ipadx=15, ipady=7)
    add_button = tk.Button(mid_frame, text="Add Account", font=button_font,
                           bg=ADD_BTN_COLOR, bd=3, command=lambda: AccountWindow(root))
    add_button.config(highlightbackground=HIGHLIGHT_COLOR)
    add_button.pack(side="left", ipadx=15, ipady=7, padx=(31, 1))

    # Bottom Frame
    info_label = tk.Label(bot_frame, width=50, height=6,
                          justify=tk.LEFT, bg=MAIN_COLOR, font=("Arial", 16))
    info_label.pack()

    status_bar = tk.Label(root, bd=1, relief=tk.SUNKEN, anchor=tk.E, bg=MAIN_COLOR)

    # Reserve space for the controls before giving the list the remaining room.
    status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    bot_frame.pack(side=tk.BOTTOM)
    mid_frame.pack(side=tk.BOTTOM)
    top_frame.pack(fill=tk.BOTH, expand=True)

    # Measure the minimum with three account rows, then restore the opening size.
    opening_list_height = listbox.cget("height")
    listbox.configure(height=3)
    root.update_idletasks()
    root.minsize(root.winfo_reqwidth(), root.winfo_reqheight())
    listbox.configure(height=opening_list_height)

    if open_vault():
        root.mainloop()
    else:
        root.destroy()
    logger.info("Lockbox closed")
