"""
Egg-based discovery test loader.

This plugin implements nose2's automatic test module discovery inside Egg Files.
It looks for test modules in packages whose names start
with 'test', then fires the :func:`loadTestsFromModule` hook for each
one to allow other plugins to load the actual tests.

It also fires :func:`handleFile` for every file that it sees, and
:func:`matchPath` for every python module, to allow other plugins to
load tests from other kinds of files and to influence which modules
are examined for tests.

"""
import logging
import os

from nose2 import events

from nose2.plugins.loader import discovery

__unittest = True
log = logging.getLogger(__name__)

try:
    import pkg_resources
except ImportError:
    pkg_resources = None


class EggDiscoveryLoader(events.Plugin, discovery.Discoverer):
    """Loader plugin that can discover tests inside Egg Files"""
    alwaysOn = True
    configSection = 'discovery'

    def registerInSubprocess(self, event):
        event.pluginClasses.append(self.__class__)

    def loadTestsFromName(self, event):
        """Load tests from module named by event.name"""
        return discovery.Discoverer.loadTestsFromName(self, event)

    def loadTestsFromNames(self, event):
        """Discover tests if no test names specified"""
        return discovery.Discoverer.loadTestsFromNames(self, event)

    def _checkIfPathIsOK(self, start_dir):
        if not os.path.exists(os.path.abspath(start_dir)):
            raise OSError("%s does not exist" % os.path.abspath(start_dir))

    def _find_tests_in_egg_dir(self, event, rel_path, dist):
        """TODO: Implement this function"""
        try:
            # Check if the relative path exists in the distribution
            if not dist.has_resource(rel_path):
                return
            
            # If it's a directory/package, explore its contents
            if dist.resource_isdir(rel_path):
                try:
                    for item in dist.resource_listdir(rel_path):
                        if item.startswith('.'):
                            continue
                        item_path = rel_path + '/' + item if rel_path else item
                    
                        # Fire handleFile event for all files
                        fh_event = events.HandleFileEvent(loader=self, name=item, path=item_path)
                        self.session.hooks.handleFile(fh_event)
                        if fh_event.handled:
                            yield fh_event.extraTests
                            continue
                    
                        # Check if it's a Python module
                        if item.endswith('.py') or dist.resource_isdir(item_path):
                            module_name = item[:-3] if item.endswith('.py') else item
                            full_module_name = rel_path.replace('/', '.') + '.' + module_name if rel_path else module_name
                        
                            # Fire matchPath event
                            mp_event = events.MatchPathEvent(name=full_module_name, path=item_path)
                            self.session.hooks.matchPath(mp_event)
                            if mp_event.handled and not mp_event.match:
                                continue
                            
                            # Check if it's a test module/package
                            if module_name.startswith('test') or item_path.find('test') != -1:
                                if item.endswith('.py'):
                                    # It's a test module
                                    try:
                                        module = dist._get_module(full_module_name)
                                        if module:
                                            ltfm_event = events.LoadFromModuleEvent(loader=self, module=module)
                                            self.session.hooks.loadTestsFromModule(ltfm_event)
                                            if ltfm_event.extraTests:
                                                yield ltfm_event.extraTests
                                    except (ImportError, AttributeError):
                                        pass
                                else:
                                    # It's a package, recurse into it
                                    for test in self._find_tests_in_egg_dir(event, item_path, dist):
                                        yield test
                except OSError:
                    pass
        except (AttributeError, OSError):
            pass

    def _find_tests_in_dir(self, event, full_path, top_level):
        if os.path.exists(full_path):
            return
        elif pkg_resources and full_path.find('.egg') != -1:
            egg_path = full_path.split('.egg')[0] + '.egg'
            for dist in pkg_resources.find_distributions(egg_path):
                for modname in dist._get_metadata('top_level.txt'):
                    for test in self._find_tests_in_egg_dir(
                        event, modname, dist):
                        yield test
