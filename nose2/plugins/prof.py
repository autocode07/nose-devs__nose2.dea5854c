"""
Profile test execution using hotshot.

This plugin implements :func:`startTestRun` and replaces
``event.executeTests`` with :meth:`hotshot.Profile.runcall`. It
implements :func:`beforeSummaryReport` to output profiling information
before the final test summary time. Config file options ``filename``,
``sort`` and ``restrict`` can be used to change where profiling
information is saved and how it is presented.

"""
try:
    import hotshot
    from hotshot import stats
except ImportError:
    hotshot, stats = None, None
import logging
import os
import tempfile

from nose2 import events, util

log = logging.getLogger(__name__)
__unittest = True


class Profiler(events.Plugin):
    """Profile the test run"""
    configSection = 'profiler'
    commandLineSwitch = 'P', 'profile', 'Run tests under profiler'

    def __init__(self):
        """TODO: Implement this function"""
        super(Profiler, self).__init__()
        self.pfile = None
        self.profiler = None
        
    def register(self):
        """Don't register if hotshot is not found"""
        """TODO: Implement this function"""
        if hotshot is None:
            return False
        return super(Profiler, self).register()

    def startTestRun(self, event):
        """Set up the profiler"""
        """TODO: Implement this function"""
        if hotshot is None:
            return
            
        self.pfile = self.createPfile()
        self.profiler = hotshot.Profile(self.pfile)
        
        # Replace the executeTests method with profiled version
        event.executeTests = lambda: self.profiler.runcall(event.executeTests)

    def beforeSummaryReport(self, event):
        """Output profiling results"""
        """TODO: Implement this function"""
        if hotshot is None or self.profiler is None:
            return
            
        self.profiler.close()
        
        # Load and display statistics
        prof_stats = stats.load(self.pfile)
        
        # Apply sorting from config
        sort_by = self.config.as_str('sort', default='cumulative')
        prof_stats.sort_stats(sort_by)
        
        # Apply restriction from config  
        restrict = self.config.as_list('restrict', default=[])
        
        if restrict:
            prof_stats.print_stats(*restrict)
        else:
            prof_stats.print_stats()

    def createPfile(self):
        """TODO: Implement this function"""
        filename = self.config.as_str('filename', default=None)
        if filename:
            return filename
        else:
            # Create a temporary file
            fd, fname = tempfile.mkstemp(suffix='.prof', prefix='nose2-')
            os.close(fd)
            return fname
