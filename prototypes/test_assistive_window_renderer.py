from html.parser import HTMLParser
import unittest

from assistive_window_renderer import render_display
from assistive_window_replay import AssistiveWindowReplay, Window


class Fragment(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.starts = []
        self.text = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.starts.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


class AssistiveWindowRendererTest(unittest.TestCase):
    def setUp(self):
        self.replay = AssistiveWindowReplay()

    def window(self, receiver, scene='Synthetic itinerary', mode='display'):
        return self.replay.prepare(receiver, scene, mode=mode, explicit=True)

    def render(self, receiver, window, summary='Synthetic preview'):
        return render_display(self.replay, receiver, window, summary=summary)

    def test_selected_pad_and_pc_render_distinct_article_variants(self):
        for kind, label in [('PAD', 'tablet'), ('PC', 'computer')]:
            receiver = self.replay.select(kind, explicit=True)
            window = self.window(receiver)
            parsed = Fragment(self.render(receiver, window))
            self.assertEqual(parsed.starts, [
                ('article', {'class': f'assistive-window assistive-window-{label}'}),
                ('h1', {}), ('p', {}),
            ])
            self.assertEqual(parsed.text, ['Synthetic itinerary', 'Synthetic preview'])

    def test_scene_and_summary_remain_inert_text(self):
        receiver = self.replay.select('PC', explicit=True)
        title = 'Story <chapter> & notes'
        summary = 'First <section> includes "quotes"'
        parsed = Fragment(self.render(receiver, self.window(receiver, title), summary))
        self.assertEqual([tag for tag, _ in parsed.starts], ['article', 'h1', 'p'])
        self.assertEqual(parsed.text, [title, summary])

    def test_no_fragment_for_replaced_disconnected_or_foreign_display(self):
        pad = self.replay.select('PAD', explicit=True)
        first = self.window(pad)
        newer = self.window(pad)
        self.assertIsNone(self.render(pad, first))
        reconstructed = Window(pad, newer.scene, newer.allows_writing)
        self.assertIsNone(self.render(pad, reconstructed))
        foreign = AssistiveWindowReplay().select('PAD', explicit=True)
        self.assertIsNone(self.render(foreign, newer))
        self.assertTrue(self.replay.disconnect(pad))
        self.assertIsNone(self.render(pad, newer))

    def test_write_window_has_no_display_fragment_or_input_control(self):
        pc = self.replay.select('PC', explicit=True)
        display = self.window(pc)
        write = self.window(pc, mode='write')
        self.assertIsNone(self.render(pc, display))
        self.assertIsNone(self.render(pc, write))
        self.assertIsNotNone(self.render(pc, self.window(pc)))

    def test_blank_or_oversized_copy_is_not_rendered(self):
        pc = self.replay.select('PC', explicit=True)
        display = self.window(pc)
        for text in (None, '', '   ', 'a' * 241):
            self.assertIsNone(self.render(pc, display, text))
