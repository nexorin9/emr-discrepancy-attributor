import { Command } from 'commander';
import { checkCommand } from './commands/check.js';
import { listCommand } from './commands/list.js';
import { exportCommand } from './commands/export.js';

const program = new Command();

program
  .name('emr-cli')
  .description('EMR Discrepancy Attributor CLI')
  .version('1.0.0');

program.addCommand(checkCommand);
program.addCommand(listCommand);
program.addCommand(exportCommand);

program.parse(process.argv);