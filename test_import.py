try:
    import stark
    print("Successfully imported stark module")
except Exception as e:
    print(f"Error importing stark module: {e}")

try:
    from built_in_plugins import BuiltInPlugins
    print("Successfully imported BuiltInPlugins from built_in_plugins")
except Exception as e:
    print(f"Error importing BuiltInPlugins: {e}")