"""Frozen executable entry point for the interactive terminal agent."""

from runtimeCompatibility import enableSetuptoolsDistutilsShim

enableSetuptoolsDistutilsShim()

from main import mainAgentHandler

if __name__ == "__main__":
    
    mainAgentHandler()
