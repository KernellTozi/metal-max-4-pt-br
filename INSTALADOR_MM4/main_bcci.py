"""Instalador público da tradução PT-BR de Metal Max 4."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from time import monotonic, sleep

from mm4_installer.bcci_setup import Cancelled, install


def diagnose_interface(package, args):
    from mm4_installer.bcci_gui import BCCIWindow, new_root

    root = new_root()
    try:
        app = BCCIWindow(root, package)
        if args.edicao is not None:
            app.edition.set(args.edicao)
        if args.modo is not None:
            app.mode.set(args.modo)
        if args.saida is not None:
            app.destination.set(str(args.saida))
        original = (args.rom, args.update, args.dlc)
        for i, path in enumerate(original[:app.input_count()]):
            if path is not None:
                app.select_file(i, path)
        deadline = monotonic() + 60
        while 'checking' in app.validation and monotonic() < deadline:
            root.update()
            sleep(0.04)
        root.update()
        return {
            'tamanho': [root.winfo_width(), root.winfo_height()],
            'modo_padrao': app.mode.get(),
            'edicao': app.edition.get(),
            'campos_visiveis': [bool(field.winfo_ismapped()) for field in app.fields],
            'botao_visivel': bool(app.go.winfo_viewable()),
            'botao_habilitado': not app.go.instate(['disabled']),
            'validacao': app.validation,
            'mensagens': [w.cget('text') for w in app.badges],
            'alerta_dlc_visivel': bool(app.info_dlc.winfo_viewable()),
        }
    finally:
        root.destroy()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--diagnostico', choices=('interface', 'instalar', 'retomar'))
    parser.add_argument('--modo', choices=('bundle', 'full'))
    parser.add_argument('--edicao', choices=('base', 'completa'))
    for name in ('rom', 'update', 'dlc', 'saida', 'relatorio', 'desktop', 'pacotes'):
        parser.add_argument('--' + name, type=Path)
    args = parser.parse_args()
    frozen = getattr(sys, 'frozen', False)
    package = args.pacotes or (Path(sys._MEIPASS) / 'traducao' if frozen else
                              Path(__file__).resolve().parent.parent / 'FINAL/03_PATCH_TRADUCAO')
    if args.diagnostico:
        if args.relatorio is None:
            parser.error('Informe --relatorio para o diagnóstico.')
        report = {'empacotado': frozen}
        try:
            if args.diagnostico == 'interface':
                report.update(diagnose_interface(package, args))
            else:
                resume = args.diagnostico == 'retomar'
                base = args.edicao == 'base'
                source = (args.rom,) if base else (args.rom, args.update, args.dlc)
                if not args.saida or (not resume and not all(source)):
                    raise ValueError('Informe o destino e os arquivos exigidos pela edição selecionada.')
                steps = report['etapas'] = []
                full = args.modo == 'full' if args.modo else resume
                result = install(package, source, args.saida, full=full, base=base,
                                 resume=resume, desktop=args.desktop, emit=steps.append)
                report['saida'], report['azahar'], report['atalho'] = (str(p) if p else None for p in result)
        except (ValueError, OSError, Cancelled) as exc:
            report.update(ok=False, erro=str(exc))
        else:
            report['ok'] = True
        args.relatorio.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        return 0 if report['ok'] else 1
    from mm4_installer.bcci_gui import BCCIWindow, new_root

    root = new_root()
    BCCIWindow(root, package)
    root.mainloop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
