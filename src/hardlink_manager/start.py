import sys
sys.path.insert(0, 'src')

if __name__ == '__main__':
    from hardlink_manager.gui import MainWindow
    app = MainWindow()
    app.run()