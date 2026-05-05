import axios from 'axios';
import { Command } from 'commander';
import chalk from 'chalk';

export const listCommand = new Command('list')
  .description('List discrepancy records')
  .option('-d, --department <name>', 'Filter by department')
  .option('-t, --type <type>', 'Filter by discrepancy type')
  .option('-l, --limit <number>', 'Limit number of results', '50')
  .action(async (options) => {
    try {
      const params = new URLSearchParams();
      if (options.department) params.append('department', options.department);
      if (options.type) params.append('type', options.type);
      params.append('limit', options.limit);

      const response = await axios.get(`http://localhost:8000/records?${params.toString()}`);

      if (response.data.length === 0) {
        console.log(chalk.yellow('No records found'));
        return;
      }

      console.log(chalk.green(`Found ${response.data.length} records:`));
      response.data.forEach((record: any, index: number) => {
        console.log(`\n${index + 1}. [${record.discrepancy_type}] ${record.patient_id}`);
        console.log(`   Field: ${record.field_name}`);
        console.log(`   Risk: ${record.risk_level}`);
      });
    } catch (error: any) {
      console.error(chalk.red('List failed:'), error.message);
      process.exit(1);
    }
  });