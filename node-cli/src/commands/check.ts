import axios from 'axios';
import { Command } from 'commander';
import chalk from 'chalk';

export const checkCommand = new Command('check')
  .description('Execute discrepancy check on EMR data')
  .requiredOption('-h, --homepage <path>', 'Path to homepage Excel file')
  .requiredOption('-e, --emr-dir <path>', 'Path to EMR documents directory')
  .option('-o, --output <path>', 'Output file path for results (JSON)')
  .option('-f, --format <format>', 'Output format (json|table)', 'json')
  .action(async (options) => {
    try {
      const response = await axios.post('http://localhost:8000/check', {
        homepage_path: options.homepage,
        emr_dir: options.emrDir
      });

      if (options.output) {
        const fs = await import('fs');
        fs.writeFileSync(options.output, JSON.stringify(response.data, null, 2));
        console.log(chalk.green(`Results saved to ${options.output}`));
      } else {
        console.log(chalk.green('Check completed successfully'));
        console.log(JSON.stringify(response.data, null, 2));
      }
    } catch (error: any) {
      console.error(chalk.red('Check failed:'), error.message);
      process.exit(1);
    }
  });