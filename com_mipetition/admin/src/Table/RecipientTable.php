<?php
/**
 * @package     Joomla.Administrator
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Administrator\Table;

\defined('_JEXEC') or die;

use Joomla\CMS\Table\Table;
use Joomla\Database\DatabaseInterface;

/**
 * Table class for petition recipients.
 */
class RecipientTable extends Table
{
    /**
     * Constructor.
     *
     * @param   DatabaseInterface  $db  Database connector object.
     */
    public function __construct(DatabaseInterface $db)
    {
        parent::__construct('#__mipetition_recipients', 'id', $db);
    }
}
