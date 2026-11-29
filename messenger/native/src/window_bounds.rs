use gtk::{glib, prelude::*};
use std::cell::Cell;
use std::rc::Rc;

fn available(window: &gtk::ApplicationWindow) -> (i32, i32) {
    let display = gtk::prelude::WidgetExt::display(window);
    let monitor = window.surface().and_then(|surface| display.monitor_at_surface(&surface))
        .or_else(|| display.monitors().item(0).and_then(|item| item.downcast::<gtk::gdk::Monitor>().ok()));
    let Some(monitor) = monitor else { return (1024, 600) };
    let geometry = monitor.geometry();
    // Leave room for the desktop panel, dock and window decoration.
    ((geometry.width() - 64).max(320), (geometry.height() - 160).max(240))
}

pub fn attach(window: &gtk::ApplicationWindow) {
    let bounds = available(window);
    window.set_default_size(1180.min(bounds.0), 760.min(bounds.1));
    let previous = Rc::new(Cell::new(bounds));
    let weak = window.downgrade();
    glib::timeout_add_seconds_local(1, move || {
        let Some(window) = weak.upgrade() else { return glib::ControlFlow::Break };
        let bounds = available(&window);
        if bounds != previous.replace(bounds) && !window.is_maximized() && !window.is_fullscreen() {
            window.set_default_size(window.width().min(bounds.0), window.height().min(bounds.1));
        }
        glib::ControlFlow::Continue
    });
}
