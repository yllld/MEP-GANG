# -*- coding: utf-8 -*-

try:
    import clr
    clr.AddReference("PresentationFramework")
    clr.AddReference("PresentationCore")
    clr.AddReference("WindowsBase")
except Exception:
    pass

import System
from System.Windows import Window
from System.Windows.Media import SolidColorBrush

from ui.chat_panel import ChatPanel
from ui.theme import COLOR_BG


class ChatWindow(Window):
    def __init__(self):
        Window.__init__(self)
        self.Title = "MEP Assistant"
        self.Width = 920
        self.Height = 680
        self.MinWidth = 650
        self.MinHeight = 460
        self.ResizeMode = System.Windows.ResizeMode.CanResizeWithGrip
        self.Background = SolidColorBrush(COLOR_BG)
        self.WindowStartupLocation = System.Windows.WindowStartupLocation.CenterScreen
        self.Topmost = True
        self.chat_panel = ChatPanel()
        self.Content = self.chat_panel