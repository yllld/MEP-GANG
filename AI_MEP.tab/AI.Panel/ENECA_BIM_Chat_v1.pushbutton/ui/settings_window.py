# -*- coding: utf-8 -*-

try:
    import clr
    clr.AddReference("PresentationFramework")
    clr.AddReference("PresentationCore")
    clr.AddReference("WindowsBase")
except Exception:
    pass

import System
from System.Windows import Window, Thickness, HorizontalAlignment, VerticalAlignment, TextWrapping
from System.Windows.Controls import (
    StackPanel, Grid, TextBlock, PasswordBox, Button, Border,
    RowDefinition, ColumnDefinition, Orientation
)
from System.Windows.Media import SolidColorBrush
from System.Windows import GridLength, GridUnitType, FontWeights

from ui.theme import (
    COLOR_BG, COLOR_CARD_ALT, COLOR_ACCENT, COLOR_ACCENT2,
    COLOR_TEXT, COLOR_SUBTEXT, COLOR_INPUT_BG, COLOR_BORDER,
    COLOR_SEND_BTN, COLOR_BTN_TEXT
)


class SettingsWindow(Window):
    def __init__(self, config):
        Window.__init__(self)
        self.Title = u"Настройки API"
        self.Width = 520
        self.MinWidth = 480
        self.SizeToContent = System.Windows.SizeToContent.Height
        self.ResizeMode = System.Windows.ResizeMode.NoResize
        self.WindowStartupLocation = System.Windows.WindowStartupLocation.CenterOwner
        self.Background = SolidColorBrush(COLOR_BG)
        self.Topmost = True
        self.api_key = (config.get("api_key") or "").strip()

        root = Border(Padding=Thickness(24), Background=SolidColorBrush(COLOR_BG))
        stack = StackPanel()
        root.Child = stack

        stack.Children.Add(TextBlock(
            Text=u"Настройки API",
            Foreground=SolidColorBrush(COLOR_ACCENT),
            FontSize=22,
            FontWeight=FontWeights.Bold,
            Margin=Thickness(0, 0, 0, 6)
        ))
        stack.Children.Add(TextBlock(
            Text=u"Укажите личный API KEY. URL и Model показаны только для справки.",
            Foreground=SolidColorBrush(COLOR_SUBTEXT),
            FontSize=12,
            TextWrapping=TextWrapping.Wrap,
            Margin=Thickness(0, 0, 0, 18)
        ))

        stack.Children.Add(self._make_label(u"API KEY"))
        self.api_key_box = PasswordBox()
        self.api_key_box.Password = self.api_key
        self.api_key_box.Height = 36
        self.api_key_box.Padding = Thickness(10, 6, 10, 6)
        self.api_key_box.Background = SolidColorBrush(COLOR_INPUT_BG)
        self.api_key_box.Foreground = SolidColorBrush(COLOR_TEXT)
        self.api_key_box.BorderBrush = SolidColorBrush(COLOR_BORDER)
        self.api_key_box.Margin = Thickness(0, 0, 0, 18)
        stack.Children.Add(self.api_key_box)

        stack.Children.Add(self._make_info_row(u"URL", config.get("base_url") or ""))
        stack.Children.Add(self._make_info_row(u"Model", config.get("model") or ""))

        self.status_text = TextBlock(
            Text=u"",
            Foreground=SolidColorBrush(COLOR_SUBTEXT),
            FontSize=11,
            TextWrapping=TextWrapping.Wrap,
            Margin=Thickness(0, 8, 0, 0)
        )
        stack.Children.Add(self.status_text)

        button_row = StackPanel(
            Orientation=Orientation.Horizontal,
            HorizontalAlignment=HorizontalAlignment.Right,
            Margin=Thickness(0, 20, 0, 0)
        )
        cancel_btn = Button(
            Content=u"Отмена",
            Height=36,
            MinWidth=96,
            Margin=Thickness(0, 0, 10, 0),
            Padding=Thickness(14, 4, 14, 4),
            Background=SolidColorBrush(COLOR_CARD_ALT),
            Foreground=SolidColorBrush(COLOR_TEXT),
            BorderBrush=SolidColorBrush(COLOR_BORDER)
        )
        cancel_btn.Click += self._on_cancel
        save_btn = Button(
            Content=u"Сохранить",
            Height=36,
            MinWidth=116,
            Padding=Thickness(16, 4, 16, 4),
            Background=SolidColorBrush(COLOR_SEND_BTN),
            Foreground=SolidColorBrush(COLOR_BTN_TEXT),
            BorderBrush=SolidColorBrush(COLOR_ACCENT2)
        )
        save_btn.Click += self._on_save
        button_row.Children.Add(cancel_btn)
        button_row.Children.Add(save_btn)
        stack.Children.Add(button_row)

        self.Content = root

    def _make_label(self, text):
        return TextBlock(
            Text=text,
            Foreground=SolidColorBrush(COLOR_SUBTEXT),
            FontSize=11,
            FontWeight=FontWeights.Bold,
            Margin=Thickness(0, 0, 0, 6)
        )

    def _make_info_row(self, label, value):
        card = Border(
            Background=SolidColorBrush(COLOR_CARD_ALT),
            BorderBrush=SolidColorBrush(COLOR_BORDER),
            BorderThickness=Thickness(1),
            CornerRadius=System.Windows.CornerRadius(8),
            Padding=Thickness(12, 10, 12, 10),
            Margin=Thickness(0, 0, 0, 10)
        )
        grid = Grid()
        first_col = ColumnDefinition()
        first_col.Width = GridLength(86)
        second_col = ColumnDefinition()
        second_col.Width = GridLength(1, GridUnitType.Star)
        grid.ColumnDefinitions.Add(first_col)
        grid.ColumnDefinitions.Add(second_col)

        label_text = TextBlock(
            Text=label,
            Foreground=SolidColorBrush(COLOR_SUBTEXT),
            FontSize=11,
            FontWeight=FontWeights.Bold,
            VerticalAlignment=VerticalAlignment.Center
        )
        value_text = TextBlock(
            Text=value,
            Foreground=SolidColorBrush(COLOR_TEXT),
            FontSize=12,
            TextWrapping=TextWrapping.Wrap,
            VerticalAlignment=VerticalAlignment.Center
        )
        Grid.SetColumn(label_text, 0)
        Grid.SetColumn(value_text, 1)
        grid.Children.Add(label_text)
        grid.Children.Add(value_text)
        card.Child = grid
        return card

    def _on_cancel(self, sender, e):
        self.DialogResult = False
        self.Close()

    def _on_save(self, sender, e):
        self.api_key = (self.api_key_box.Password or "").strip()
        self.DialogResult = True
        self.Close()
