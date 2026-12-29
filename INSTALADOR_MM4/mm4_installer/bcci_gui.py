"""Interface pública do instalador de Metal Max 4."""

import ctypes
import os
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
import tkinter as tk
from tkinter import filedialog, font, messagebox, ttk
import webbrowser

from . import base_setup
from .bcci_setup import (
    APP_ICON, ASSETS, EXTENSIONS, GAME, LABELS, PUBLIC_VERSION, Cancelled, KnownDLC, install, read_package, validate_file,
)
from .appearance import BG, BLUE, BORDER, ERROR, MUTED, NAVY, OK, TEAL, WARNING, WHITE, work_area
from .windows import launch


DESCRIPTIONS = (
    'Selecione o cartucho original japonês de Metal Max 4 em formato .3ds ou .cci.',
    'Selecione o arquivo CIA da atualização japonesa 1.1.',
    'Selecione o arquivo CIA da DLC completa compatível com esta tradução.',
    'Escolha onde deseja salvar o jogo traduzido e os arquivos necessários.',
)
AZAHAR_INFO = (
    'Metal Max 4 utiliza o jogo base, a atualização 1.1 e os conteúdos adicionais da DLC. A instalação '
    'separada desses componentes pode apresentar problemas de compatibilidade em determinados emuladores.\n\n'
    'O Azahar oferece suporte ao formato BCCI, que permite reunir esses componentes em um único arquivo, '
    'simplificando a organização e a execução do jogo.\n\n'
    'Além disso, o Azahar é um projeto gratuito, de código aberto e em desenvolvimento ativo, que dá '
    'continuidade ao trabalho iniciado pelo Citra.\n\n'
    'Por esses motivos, escolhemos o Azahar como emulador de referência para nossa tradução.\n\n'
    'Outros emuladores, como Citra e Lemon, não possuem compatibilidade garantida com o método utilizado neste projeto.'
)
FOLDER = 'Metal Max 4 PT-BR'
REPOSITORY = 'https://github.com/KernellTozi/metal-max-4-pt-br'
NEWS = (
    'O modo Jogo base usa só a ROM japonesa e gera um cartucho .3ds em português.\n\n'
    'A edição Completa continua disponível com Update 1.1 e DLC. Você pode baixar e configurar o Azahar nos dois modos.\n\n'
    'O guia de aplicação manual e o BPS avulso do jogo base estão no repositório.'
)
DLC_INFO = (
    'Durante o desenvolvimento e os testes da tradução, identificamos problemas nesta versão da DLC, incluindo:\n\n'
    '• Veículos repetidos ou com informações inválidas.\n'
    '• Pinturas incompletas.\n'
    '• Travamentos ao selecionar determinados personagens.\n'
    '• Lentidão excessiva em algumas lojas.\n'
    '• Conteúdos ausentes ou inconsistentes.\n\n'
    'Esses problemas pertencem à versão da DLC utilizada e não são causados pela tradução.\n\n'
    'Por esse motivo, nossa tradução utiliza como referência a edição Archive de 532 conteúdos, validada '
    'durante os testes da campanha.\n\nSelecione uma cópia compatível para continuar.'
)


def new_root():
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('KernellTozi.MM4PTBR.Instalador')
    register = ctypes.windll.gdi32.AddFontResourceExW
    register.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
    for name in ('Cabin-Medium.ttf', 'Cabin-Bold.ttf'):
        register(str(ASSETS / name), 0x10, None)
    return tk.Tk()


class BCCIWindow:
    def __init__(self, root, package_dir):
        self.root, self.package_dir = root, package_dir
        self.events, self.cancel = Queue(), Event()
        self.running = self.closing = False
        self.result = None
        self.files = [tk.StringVar() for _ in LABELS]
        self.validation = [None] * 3
        self.tokens = [Event() for _ in LABELS]
        self.destination = tk.StringVar(value=str(Path.home() / base_setup.FOLDER))
        self.edition = tk.StringVar(value='base')
        self.task = tk.StringVar(value='new')
        self.mode = tk.StringVar(value='full')
        self.status = tk.StringVar(value='Selecione os arquivos originais para começar.')
        self.controls, self.messages, self.badges, self.errors = [], [], [], []
        self.fields = []
        self.info_dlc = None
        self.family = 'Cabin' if 'Cabin' in font.families(root) else 'Segoe UI'
        try:
            self.manifest, _ = read_package(package_dir)
        except (ValueError, OSError) as exc:
            self.manifest = None
            self.status.set(str(exc))

        root.title('Metal Max 4 — Instalador PT-BR')
        root.configure(bg=BG)
        root.iconbitmap(default=str(APP_ICON))
        root.protocol('WM_DELETE_WINDOW', self.close)
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('.', font=(self.family, 10), foreground=NAVY, background=WHITE)
        style.configure('TButton', padding=(12, 6), bordercolor=BORDER, lightcolor=WHITE, darkcolor=WHITE)
        style.map('TButton', background=[('active', WHITE), ('pressed', WHITE)],
                  bordercolor=[('focus', BLUE), ('active', BLUE)])
        style.configure('Primary.TButton', background=BLUE, foreground=WHITE, padding=(17, 8),
                        font=(self.family, 11, 'bold'), lightcolor=BLUE, darkcolor=BLUE)
        style.map('Primary.TButton', background=[('disabled', '#DFE9F2'), ('active', BLUE), ('pressed', BLUE)],
                  foreground=[('disabled', MUTED)], bordercolor=[('focus', TEAL)])
        style.configure('Info.TButton', padding=(13, 8), font=(self.family, 11, 'bold'), foreground=BLUE)
        style.configure('Choice.Toolbutton', padding=(12, 8), anchor='center',
                        font=(self.family, 10, 'bold'), background='#F6F9FC', foreground=NAVY)
        style.map('Choice.Toolbutton',
                  background=[('disabled', '#F0F3F7'), ('selected', BLUE), ('active', '#E5EFF8')],
                  foreground=[('disabled', MUTED), ('selected', WHITE)])
        style.configure('Horizontal.TProgressbar', background=TEAL, troughcolor='#DFE9F2')
        style.configure('TEntry', fieldbackground=WHITE)
        style.map('TEntry', fieldbackground=[('readonly', WHITE)])

        page = tk.Frame(root, bg=BG, padx=20, pady=14)
        page.pack(fill='both', expand=True)
        header = tk.Frame(page, bg=BG)
        header.pack(fill='x', pady=(0, 9))
        shape = (ASSETS / 'mascote.txt').read_text(encoding='utf-8').splitlines()
        icon = tk.PhotoImage(width=len(shape[0]), height=len(shape))
        for row, line in enumerate(shape):
            for col, cell in enumerate(line):
                if cell == '#':
                    icon.put(TEAL, (col, row))
        self.mascot = icon.zoom(2, 2)
        ttk.Button(header, text='Por que escolhemos o Azahar?', style='Info.TButton',
                   command=lambda: self.show_info('Por que escolhemos o Azahar?', AZAHAR_INFO, website=True)).pack(side='right')
        ttk.Button(header, text='Novidades', style='Info.TButton',
                   command=lambda: self.show_info('Novidades', NEWS, website=REPOSITORY)).pack(side='right', padx=(0, 7))
        tk.Label(header, image=self.mascot, bg=BG).pack(side='left', padx=(0, 9))
        self.label(header, 'Metal Max 4', 21, True, bg=BG).pack(anchor='w')
        self.label(header, f'Instalador da tradução PT-BR v{PUBLIC_VERSION}', 11, bg=BG).pack(anchor='w')

        footer = tk.Frame(page, bg=BG)
        footer.pack(fill='x', side='bottom', pady=(8, 0))
        self.label(footer, '', bg=BG, textvariable=self.status, wraplength=685).pack(fill='x')
        self.progress = ttk.Progressbar(footer, maximum=100, mode='determinate')
        self.progress.pack(fill='x', pady=(4, 7))
        row = tk.Frame(footer, bg=BG)
        row.pack(fill='x')
        self.label(row, 'Kernell Tozi — 2026', 9, bg=BG).pack(side='left')
        self.go = ttk.Button(row, text='Continuar', style='Primary.TButton', command=self.start)
        self.go.pack(side='right')
        self.stop = ttk.Button(row, text='Cancelar', command=self.cancel_build)
        self.open_output = ttk.Button(row, text='Abrir pasta', command=self.show_output)
        self.open_output.pack(side='right', padx=(0, 7))
        self.open_output.state(['disabled'])
        self.open_emulator = ttk.Button(row, text='Abrir jogo', command=self.start_emulator)

        # Fixed footer remains accessible if DPI or a smaller display requires scrolling.
        body = tk.Frame(page, bg=BG)
        body.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(body, bd=0, highlightthickness=0, bg=BG)
        self.scroll = ttk.Scrollbar(body, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        content = tk.Frame(self.canvas, bg=BG)
        content_window = self.canvas.create_window(0, 0, window=content, anchor='nw')
        self.canvas.bind('<Configure>', lambda event: self.canvas.itemconfigure(content_window, width=event.width))
        content.bind('<Configure>', lambda _: self.sync_scroll(content))
        self.canvas.bind_all('<MouseWheel>', lambda e: self.canvas.yview_scroll(-int(e.delta / 120), 'units'))
        choices = tk.Frame(content, bg=WHITE, padx=12, pady=7, highlightbackground=BORDER, highlightthickness=1)
        choices.pack(fill='x', pady=(0, 7))
        self.choices(choices, 'Ação', 'Escolha se vai instalar do zero ou retomar uma instalação existente.',
                     self.task, (('new', 'Nova instalação'), ('resume', 'Atualizar ou retomar')))
        self.choices(choices, 'Edição', 'Escolha a edição de acordo com os arquivos que você tem.',
                     self.edition, (('base', 'Jogo base'), ('completa', 'Completa · Update 1.1 e DLC')))
        self.edition_description = self.label(choices, '', 9, fg=MUTED, wraplength=650)
        self.edition_description.pack(fill='x', pady=(4, 0))
        fields = tk.Frame(content, bg=WHITE, padx=12, pady=7, highlightbackground=BORDER, highlightthickness=1)
        fields.pack(fill='x')
        for i, value in enumerate((*self.files, self.destination)):
            self.field(fields, i, value)

        modes = tk.Frame(content, bg=WHITE, padx=12, pady=6, highlightbackground=BORDER, highlightthickness=1)
        modes.pack(fill='x', pady=(7, 0))
        self.radio(modes, 'full', 'Instalar o jogo com Azahar',
                   'Baixa o Azahar oficial, configura a tradução e cria um atalho na área de trabalho.')
        self.output_option, self.output_description = self.radio(modes, 'bundle', '', '')
        self.destination.trace_add('write', lambda *_: self.refresh())
        self.mode.trace_add('write', lambda *_: self.refresh())
        self.edition.trace_add('write', self.change_edition)
        self.task.trace_add('write', lambda *_: self.update_form())
        self.update_form()
        root.after(50, self.poll)
        root.update_idletasks()
        left, top, right, bottom = work_area(root)
        width = min(right-left-18, max(775, header.winfo_reqwidth()+48))
        height = min(bottom-top-42, max(595, content.winfo_reqheight()+header.winfo_reqheight()+footer.winfo_reqheight()+48))
        root.minsize(min(width, 650), min(height, 470))
        root.geometry(f'{width}x{height}+{left+(right-left-width)//2}+{top+(bottom-top-height)//2}')

    def sync_scroll(self, content):
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))
        if content.winfo_reqheight() > self.canvas.winfo_height():
            self.scroll.pack(side='right', fill='y')
        else:
            self.scroll.pack_forget()
            self.canvas.yview_moveto(0)

    def label(self, parent, text, size=10, bold=False, *, bg=WHITE, fg=NAVY, **options):
        return tk.Label(parent, text=text, bg=bg, fg=fg, font=(self.family, size, 'bold' if bold else 'normal'),
                        anchor='w', justify='left', **options)

    def field(self, parent, index, value):
        section = tk.Frame(parent, bg=WHITE)
        self.fields.append(section)
        section.pack(fill='x', pady=2)
        head = tk.Frame(section, bg=WHITE)
        head.pack(fill='x')
        self.label(head, (*LABELS, 'Pasta de destino')[index], 11, True).pack(side='left')
        if index < 3:
            badge = self.label(head, 'Aguardando arquivo.', 10, fg=MUTED)
            badge.pack(side='right')
            self.badges.append(badge)
        self.label(section, DESCRIPTIONS[index], 9, fg=MUTED).pack(fill='x')
        row = tk.Frame(section, bg=WHITE)
        row.pack(fill='x')
        button = ttk.Button(row, text='Escolher…', command=lambda: self.choose(index))
        button.pack(side='right', padx=(7, 0))
        entry = ttk.Entry(row, textvariable=value, state='readonly')
        entry.pack(side='left', fill='x', expand=True)
        self.controls.append(button)
        if index < 3:
            message = tk.Frame(section, bg=WHITE)
            self.messages.append(message)
            error = self.label(message, '', 9, fg=ERROR, wraplength=580)
            error.pack(side='left', fill='x', expand=True)
            self.errors.append(error)
            if index == 2:
                self.info_dlc = ttk.Button(message, text='Mais informações',
                                          command=lambda: self.show_info('Por que esta DLC não é compatível?', DLC_INFO))

    def radio(self, parent, value, title, description):
        widget = ttk.Radiobutton(parent, text=title, value=value, variable=self.mode)
        widget.pack(anchor='w')
        self.controls.append(widget)
        text = self.label(parent, description, 9, fg=MUTED, wraplength=680)
        text.pack(fill='x', padx=(21, 0), pady=(0, 4))
        text.bind('<Configure>', lambda e: text.configure(wraplength=e.width-3))
        return widget, text

    def choices(self, parent, title, hint, variable, options):
        group = tk.Frame(parent, bg=WHITE)
        group.pack(fill='x', pady=(3, 8))
        self.label(group, title, 10, True).pack(anchor='w')
        self.label(group, hint, 9, fg=MUTED).pack(anchor='w', pady=(1, 5))
        row = tk.Frame(group, bg=WHITE, name='opcoes')
        row.pack(fill='x')
        for index, (value, label) in enumerate(options):
            row.columnconfigure(index, weight=1, uniform='choice')
            # A moldura fica visível também nas opções desmarcadas.
            border = tk.Frame(row, bg='#6A829D', padx=1, pady=1)
            border.grid(row=0, column=index, sticky='ew', padx=(0, 7) if index == 0 else 0)
            widget = ttk.Radiobutton(border, text=label, value=value, variable=variable, style='Choice.Toolbutton')
            widget.pack(fill='both', expand=True)
            self.controls.append(widget)

    def input_count(self):
        return 1 if self.edition.get() == 'base' else len(LABELS)

    def game_name(self):
        return base_setup.GAME if self.edition.get() == 'base' else GAME

    def default_folder(self):
        return base_setup.FOLDER if self.edition.get() == 'base' else FOLDER

    def change_edition(self, *_):
        target = Path(self.destination.get())
        if target.name in (FOLDER, base_setup.FOLDER):
            self.destination.set(str(target.with_name(self.default_folder())))
        self.update_form()

    def update_form(self):
        count = self.input_count() if self.task.get() == 'new' else 0
        for i, field in enumerate(self.fields[:-1]):
            if i < count:
                field.pack(fill='x', pady=2, before=self.fields[-1])
            else:
                field.pack_forget()
        base = self.edition.get() == 'base'
        self.edition_description.configure(text=(
            'Use somente a ROM japonesa. O resultado é um cartucho traduzido .3ds.' if base
            else 'Use a ROM japonesa, o Update 1.1 e a DLC Archive para gerar o BCCI completo.'))
        self.output_option.configure(text='Gerar apenas o jogo traduzido (.3ds)' if base
                                     else 'Gerar apenas o jogo traduzido (.bcci)')
        self.output_description.configure(text='Abra o cartucho no Azahar com um perfil limpo.' if base
                                          else 'Use Azahar 2127.0 ou superior e preserve as camadas de tradução.')
        if not self.running and not self.result and self.manifest:
            self.status.set('Selecione a pasta onde esta edição já foi instalada.' if self.task.get() == 'resume'
                            else 'Selecione a ROM japonesa original.' if base
                            else 'Selecione a ROM, o Update 1.1 e a DLC Archive.')
        self.refresh()

    def show_info(self, title, text, *, website=False):
        popup = tk.Toplevel(self.root)
        popup.title(title)
        popup.transient(self.root)
        popup.configure(bg=WHITE, padx=18, pady=13)
        popup.grab_set()
        self.label(popup, title, 14, True).pack(fill='x', pady=(0, 8))
        self.label(popup, text, wraplength=490).pack(fill='both', expand=True)
        if website:
            url = 'https://azahar-emu.org/' if website is True else website
            label = 'Abrir repositório no GitHub' if url == REPOSITORY else url
            ttk.Button(popup, text=label, command=lambda: webbrowser.open(url)).pack(anchor='w', pady=7)
        ttk.Button(popup, text='Fechar', command=popup.destroy).pack(anchor='e', pady=(8, 0))
        popup.bind('<Escape>', lambda _: popup.destroy())

    def choose(self, index):
        if index == 3:
            path = filedialog.askdirectory(parent=self.root, mustexist=True)
            if path:
                folder = Path(path)
                if (folder / self.game_name()).is_file():
                    self.task.set('resume')
                elif self.task.get() == 'new':
                    folder /= self.default_folder()
                self.destination.set(str(folder))
        else:
            path = filedialog.askopenfilename(parent=self.root, filetypes=[
                (LABELS[index], ' '.join('*' + suffix for suffix in EXTENSIONS[index])), ('Todos os arquivos', '*')])
            if path:
                self.select_file(index, Path(path))

    def select_file(self, index, path):
        self.tokens[index].set()
        token = self.tokens[index] = Event()
        self.files[index].set(str(path))
        self.update_validation(index, 'checking', '')
        Thread(target=self.check_file, args=(index, path, token), daemon=True).start()

    def check_file(self, index, path, token):
        def check():
            if token.is_set():
                raise Cancelled
        try:
            if self.manifest is None:
                raise ValueError('Os recursos da tradução estão ausentes ou foram modificados.')
            validate_file(index, path, self.manifest, check)
        except Cancelled:
            return
        except KnownDLC as exc:
            state, detail = 'known', str(exc)
        except (ValueError, OSError) as exc:
            state, detail = 'invalid', str(exc)
        else:
            state, detail = 'valid', ''
        self.events.put(('validation', (index, token, state, detail)))

    def update_validation(self, index, state, detail):
        self.validation[index] = state
        title, color = {
            'checking': ('Verificando...', MUTED), 'valid': ('✓ Arquivo válido.', OK),
            'invalid': ('✗ Arquivo incompatível.', ERROR), 'known': ('✗ DLC incompatível — problemas conhecidos', WARNING),
        }[state]
        self.badges[index].configure(text=title, fg=color)
        self.errors[index].configure(text=detail)
        if detail:
            self.messages[index].pack(fill='x')
        else:
            self.messages[index].pack_forget()
        if index == 2:
            if state == 'known':
                self.info_dlc.pack(side='right', padx=(8, 0))
            else:
                self.info_dlc.pack_forget()
        self.refresh()

    def refresh(self):
        text = self.destination.get().strip()
        target = Path(text)
        self.resume = self.task.get() == 'resume'
        required = self.validation[:self.input_count()]
        ready = bool(self.manifest and text and ((target / self.game_name()).is_file() if self.resume else
                     target.parent.is_dir() and not target.exists() and all(state == 'valid' for state in required)))
        title = 'Concluir' if self.result else ('Atualizar ou retomar' if self.resume else
                ('Instalar' if self.mode.get() == 'full' else 'Gerar jogo traduzido'))
        self.go.configure(text=title)
        self.go.state(['!disabled'] if not self.running and (ready or self.result) else ['disabled'])

    def start(self):
        if self.result:
            self.close()
            return
        if self.running or self.go.instate(['disabled']):
            return
        self.running = True
        self.cancel.clear()
        for widget in self.controls:
            widget.state(['disabled'])
        self.open_output.state(['disabled'])
        self.stop.pack(side='right', padx=(0, 7))
        self.stop.state(['!disabled'])
        self.refresh()
        files = tuple(Path(v.get()) for v in self.files[:self.input_count()])
        target = Path(self.destination.get())
        Thread(target=self.worker, args=(files, target, self.mode.get() == 'full', self.resume,
                                        self.edition.get() == 'base'), daemon=True).start()

    def worker(self, files, target, full, resume, base):
        previous = -1

        def emit(message):
            nonlocal previous
            previous = -1
            self.events.put(('stage', message))

        def progress(done, total):
            nonlocal previous
            percent = min(100, 100 * done // total)
            if percent != previous:
                self.events.put(('progress', percent))
                previous = percent

        try:
            result = install(self.package_dir, files, target, full=full, resume=resume, base=base,
                             emit=emit, progress=progress, cancelled=self.cancel.is_set)
        except (ValueError, OSError, Cancelled) as exc:
            self.events.put(('finished', (None, str(exc))))
        else:
            self.events.put(('finished', (result, '')))

    def poll(self):
        try:
            while True:
                event, value = self.events.get_nowait()
                if event == 'validation':
                    index, token, state, detail = value
                    if token is self.tokens[index]:
                        self.update_validation(index, state, detail)
                elif event == 'stage':
                    self.progress.stop()
                    self.progress.configure(mode='indeterminate')
                    self.progress.start(14)
                    self.stage = value
                    self.status.set(value)
                elif event == 'progress':
                    self.progress.stop()
                    self.progress.configure(mode='determinate', value=value)
                    self.status.set(f'{self.stage} {value}%')
                elif self.finish(*value):
                    return
        except Empty:
            pass
        self.root.after(50, self.poll)

    def finish(self, result, error):
        self.running = False
        self.progress.stop()
        self.progress.configure(mode='determinate', value=100 if result else 0)
        self.stop.pack_forget()
        if self.closing:
            self.root.destroy()
            return True
        self.result = result
        if result:
            self.open_output.state(['!disabled'])
            if result[1]:
                self.open_emulator.pack(side='right', padx=(0, 7))
                self.status.set('Instalação concluída!')
            else:
                self.status.set('Cartucho traduzido gerado. Consulte o guia na pasta de destino.'
                                if self.edition.get() == 'base'
                                else 'Jogo traduzido e camadas exportados. Consulte o guia na pasta de destino.')
        else:
            folder = Path(self.destination.get())
            if (folder / self.game_name()).is_file():
                error += ' O jogo foi preservado. Use Atualizar ou retomar para continuar.'
                self.open_output.state(['!disabled'])
            self.status.set(error)
            for widget in self.controls:
                widget.state(['!disabled'])
        self.refresh()
        return False

    def cancel_build(self):
        self.cancel.set()
        self.stop.state(['disabled'])
        self.status.set('Cancelando a operação...')

    def show_output(self):
        os.startfile(self.result[0] if self.result else self.destination.get())

    def start_emulator(self):
        try:
            launch(self.result[1], self.result[0] / self.game_name())
        except OSError as exc:
            messagebox.showerror('Azahar', f'Não foi possível iniciar o Azahar.\n{exc}', parent=self.root)

    def close(self):
        if self.running:
            self.closing = True
            self.cancel_build()
        else:
            for token in self.tokens:
                token.set()
            self.root.destroy()
