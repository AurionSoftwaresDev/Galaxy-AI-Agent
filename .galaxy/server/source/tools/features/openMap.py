from source.gui.map.mapContextShared import map_window_instance


def openMap() -> dict:
    
    map_window_instance.show()
    
    map_window_instance.raise_()
    
    map_window_instance.activateWindow()
    
    return {
        "success" : True,
        "open" : True,
        "state" : map_window_instance.map_status(),
    }
